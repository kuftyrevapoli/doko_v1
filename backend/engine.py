"""Pure-Python server counterpart of public/engine.js (Doko template language)."""
from __future__ import annotations

import json
import math
import re
from decimal import Decimal, ROUND_HALF_UP, localcontext


class EngineError(ValueError):
    pass


def text(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        if isinstance(value, float):
            if not math.isfinite(value):
                return "NaN"
            if value.is_integer():
                return str(int(value))
        return str(value)
    if isinstance(value, list):
        return ",".join(text(x) for x in value)
    if isinstance(value, dict):
        return "[object Object]"
    return str(value)


def present(value):
    return bool(value) if isinstance(value, list) else value is not None and text(value).strip() != ""


def truth(value):
    if isinstance(value, (list, dict)):
        return True
    if isinstance(value, float) and math.isnan(value):
        return False
    return bool(value)


def number(value):
    if value is None:
        return 0.0
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        try:
            return float(value)
        except OverflowError:
            return math.inf
    s = text(value).strip()
    if not s:
        return 0.0
    try:
        if re.fullmatch(r"0[xX][0-9a-fA-F]+|0[bB][01]+|0[oO][0-7]+", s):
            return float(int(s, 0))
        return float(s)
    except (ValueError, OverflowError):
        return math.nan


def js_round(x):
    if not math.isfinite(x):
        raise EngineError("Некорректное выражение")
    return math.floor(x + 0.5)


def options(value):
    parts = value if isinstance(value, list) else re.split(r"[;\r\n]+", text(value))
    return list(dict.fromkeys(text(item).strip() for item in parts if text(item).strip()))


def choice_type(field):
    return "select" if field.get("type") == "text" and options(field.get("options")) else field.get("type")


# A bounded recursive-descent parser. No dynamic evaluation or Python execution.
TOKEN = re.compile(r"""\s+|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\d+(?:\.\d+)?|[A-Za-z_]\w*|===|!==|==|!=|>=|<=|&&|\|\||[+*/%(),!<>=&|\-]""", re.ASCII)
PRECEDENCE = {"||": 1, "|": 1, "&&": 2, "&": 2, "=": 3, "==": 3,
              "===": 3, "!=": 3, "!==": 3, "<": 4, ">": 4, "<=": 4,
              ">=": 4, "+": 5, "-": 5, "*": 6, "/": 6, "%": 6}


def eq(a, b):
    if isinstance(a, list):
        return any(eq(x, b) for x in a)
    if isinstance(b, list):
        return any(eq(a, x) for x in b)
    return text(a) == text(b)


def lex(source):
    source = text(source)
    if len(source) > 8192:
        raise EngineError("Слишком длинное выражение")
    pos = 0
    tokens = []
    while pos < len(source):
        m = TOKEN.match(source, pos)
        if not m:
            raise EngineError("Недопустимый символ в выражении")
        item = m.group()
        pos = m.end()
        if item.isspace():
            continue
        if item.startswith(('"', "'")):
            tokens.append(("str", re.sub(r"""\\(["'\\])""", r"\1", item[1:-1])))
        elif item[0].isdigit():
            tokens.append(("num", number(item)))
        elif re.match(r"[A-Za-z_]", item):
            tokens.append(("id", item))
        else:
            tokens.append(("op", item))
        if len(tokens) > 1024:
            raise EngineError("Слишком сложное выражение")
    return tokens


def call(name, args):
    if name == "ROUND" and len(args) in (1, 2):
        places = min(8, max(0, number(args[1]) if len(args) == 2 else 0))
        multiplier = 10 ** places
        return js_round(number(args[0]) * multiplier) / multiplier
    if name in ("MIN", "MAX") and args:
        nums = [number(x) for x in args]
        return (min if name == "MIN" else max)(nums) if not any(math.isnan(x) for x in nums) else math.nan
    if name == "SUM":
        flattened = [i for a in args for i in (a if isinstance(a, list) else [a])]
        return sum(number(x if truth(x) else 0) for x in flattened)
    if name == "ABS" and len(args) == 1:
        return abs(number(args[0]))
    if name == "IF" and len(args) == 3:
        return args[1] if truth(args[0]) else args[2]
    if name == "LEN" and len(args) == 1:
        return len(text(args[0]).encode("utf-16-le", "surrogatepass")) // 2
    if name == "EMPTY" and len(args) == 1:
        return not present(args[0])
    if name == "CONTAINS" and len(args) == 2:
        a, b = args
        if isinstance(a, list):
            return any((type(x) == type(b) or (type(x) in (int, float) and type(b) in (int, float))) and x == b for x in a)
        return text(b) in text(a)
    if name == "AND":
        return all(truth(x) for x in args)
    if name == "OR":
        return any(truth(x) for x in args)
    if name == "NOT" and len(args) == 1:
        return not truth(args[0])
    raise EngineError("Неизвестная функция или неверное число аргументов: " + name)


def binary(op, left, right):
    if op in ("=", "==", "===", "!=", "!=="):
        result = eq(left, right)
        return not result if op.startswith("!") else result
    if op in ("&&", "&"):
        return truth(left) and truth(right)
    if op in ("||", "|"):
        return truth(left) or truth(right)
    a, b = number(left), number(right)
    if op in ("<", ">", "<=", ">="):
        if not (math.isfinite(a) and math.isfinite(b)):
            a, b = text(left), text(right)
        return {"<": lambda: a < b, ">": lambda: a > b,
                "<=": lambda: a <= b, ">=": lambda: a >= b}[op]()
    if not present(left) or not present(right):
        raise EngineError("Не заполнены исходные значения")
    if op == "+":
        return a + b if math.isfinite(a) and math.isfinite(b) else text(left) + text(right)
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/":
        return a / b
    if op == "%":
        return math.fmod(a, b)
    raise EngineError("Недопустимая операция")


def expression(source, values=None):
    values = values or {}
    tokens = lex(source)
    i = 0

    def peek():
        return tokens[i][1] if i < len(tokens) else None

    def take():
        nonlocal i
        if i >= len(tokens):
            raise EngineError("Ожидается значение")
        item = tokens[i]
        i += 1
        return item

    def expect(x):
        if take()[1] != x:
            raise EngineError("Ожидается " + x)

    def atom(depth):
        if depth > 64:
            raise EngineError("Слишком большая вложенность")
        kind, value = take()
        if kind == "op" and value == "(":
            result = parse(0, depth + 1)
            expect(")")
            return result
        if kind == "op" and value in ("!", "-", "+"):
            n = atom(depth + 1)
            return not truth(n) if value == "!" else -number(n) if value == "-" else number(n)
        if kind in ("num", "str"):
            return value
        if kind == "id":
            if peek() == "(":
                take()
                args = []
                if peek() != ")":
                    while True:
                        args.append(parse(0, depth + 1))
                        if peek() != ",":
                            break
                        take()
                expect(")")
                return call(value.upper(), args)
            if value == "true":
                return True
            if value == "false":
                return False
            if value not in values:
                raise EngineError("Неизвестная переменная: " + value)
            return values[value]
        raise EngineError("Ожидается значение")

    def parse(level, depth):
        if depth > 64:
            raise EngineError("Слишком большая вложенность")
        left = atom(depth)
        while isinstance(peek(), str) and PRECEDENCE.get(peek(), 0) > level:
            op = take()[1]
            right = parse(PRECEDENCE[op], depth + 1)
            left = binary(op, left, right)
        return left

    try:
        result = parse(0, 0)
        if i != len(tokens):
            raise EngineError("Некорректное выражение")
        if isinstance(result, (int, float)) and not isinstance(result, bool):
            result = js_round(float(result) * 1e8) / 1e8
        return result
    except (ArithmeticError, TypeError, RecursionError) as ex:
        raise EngineError("Некорректное выражение") from ex


def condition(expr, values):
    if not text(expr).strip():
        return True
    try:
        return truth(expression(expr, values))
    except (EngineError, ValueError):
        m = re.fullmatch(r"\s*(\w+)\s*=\s*(.+?)\s*", text(expr), re.ASCII)
        if not m:
            return False
        value = values.get(m[1])
        return m[2] in value if isinstance(value, list) else text(value) == m[2]


def formula_refs(source):
    tokens = lex(source)
    return list(dict.fromkeys(v for i, (kind, v) in enumerate(tokens)
        if kind == "id" and v not in ("true", "false")
        and not (i+1 < len(tokens) and tokens[i+1][1] == "(")))


def numeric_ready(refs, values):
    return all(present(values.get(k)) and isinstance(values.get(k), (int, float, str))
               and not isinstance(values.get(k), bool) and math.isfinite(number(values[k])) for k in refs)


def computed(fields, answers):
    values = {f["key"]: f.get("default") if f.get("default") is not None else "" for f in fields}
    values.update(answers)
    for f in fields:
        if choice_type(f) == "multi":
            values[f["key"]] = options(values.get(f["key"]))
    formula_fields = [f for f in fields if f.get("type") == "formula"]
    # The former runtime used N+1 passes to resolve formula dependencies.
    for f in formula_fields:
        values[f["key"]] = ""
    if len(formula_fields) > 100:
        raise EngineError("Слишком много вычисляемых полей")
    for _ in range(len(formula_fields) + 1):
        for f in formula_fields:
            try:
                refs = formula_refs(f.get("formula")) if f.get("numericFormula") else None
                if refs is not None and not numeric_ready(refs, values):
                    values[f["key"]] = ""
                    continue
                result = expression(f.get("formula"), values)
                if f.get("numericFormula") and (isinstance(result, bool) or not isinstance(result, (int, float)) or not math.isfinite(result)):
                    result = ""
                values[f["key"]] = result
            except (EngineError, ValueError):
                values[f["key"]] = ""
    return values


def visible(field, values):
    return not field.get("visibleWhen") or condition(field["visibleWhen"], values)


def required(field, values):
    return visible(field, values) and bool(field.get("required") or
        field.get("requiredWhen") and condition(field["requiredWhen"], values))


def missing(fields, answers, values=None):
    values = computed(fields, answers) if values is None else values
    issues = []
    for f in fields:
        if not visible(f, values):
            continue
        value = values.get(f["key"])
        if required(f, values) and not present(value):
            issues.append(f)
            continue
        if not present(value):
            continue
        if f.get("maxLength") and len(text(value).encode("utf-16-le", "surrogatepass")) // 2 > number(f["maxLength"]):
            issues.append(f)
            continue
        if f.get("type") in ("number", "money", "percent", "formula") and not isinstance(value, bool):
            if (f.get("min") not in (None, "") and number(value) < number(f["min"])) or (
                    f.get("max") not in (None, "") and number(value) > number(f["max"])):
                issues.append(f)
    return issues


IRREGULAR = {"Иванов": "Иванова", "Петров": "Петрова", "Сидоров": "Сидорова", "Иван": "Ивана",
             "Пётр": "Петра", "Петр": "Петра", "Павел": "Павла", "Лев": "Льва",
             "Илья": "Ильи", "Мария": "Марии", "Наталья": "Натальи", "Анна": "Анны", "Любовь": "Любови"}
CONSONANTS = "бвгджзклмнпрстфхцчшщ"


def morphology(value, gram_case="nom"):
    def convert(w):
        def ends(pattern):
            return bool(re.search(pattern + "$", w, re.I))
        if gram_case == "gen":
            if w in IRREGULAR:
                return IRREGULAR[w]
            if not re.fullmatch(r"[А-ЯЁа-яё]+", w):
                return w
            for pattern, cut, suffix in [
                ("(ова|ева|ина)",1,"ой"),("(ович|евич|ич)",0,"а"),
                ("(овна|евна|ична)",1,"ы"),("(ский|цкий)",2,"ого"),
                ("ая",2,"ой"),("ий",2,"ия")]:
                if ends(pattern):
                    return (w[:-cut] if cut else w) + suffix
            if ends("а"):
                return w[:-1] + ("и" if ends("[гкхжчшщ]а") else "ы")
            if ends("[яьй]"):
                return w[:-1] + ("и" if w.endswith("я") else "я")
            if ends("[" + CONSONANTS + "]"):
                return w + "а"
        if gram_case == "dat" and ends("[А-ЯЁа-яё]"):
            for pattern,cut,suffix in [("(ова|ева|ина)",1,"ой"),("а",1,"е"),("[яьй]",1,"ю"),("["+CONSONANTS+"]",0,"у")]:
                if ends(pattern):
                    return (w[:-cut] if cut else w)+suffix
        return w
    return "".join(convert(w) for w in re.split(r"(\s+|-)", text(value)))


ONES = ["","один","два","три","четыре","пять","шесть","семь","восемь","девять"]
TENS = ["","","двадцать","тридцать","сорок","пятьдесят","шестьдесят","семьдесят","восемьдесят","девяносто"]
TEENS = ["десять","одиннадцать","двенадцать","тринадцать","четырнадцать","пятнадцать","шестнадцать","семнадцать","восемнадцать","девятнадцать"]
HUNDREDS = ["","сто","двести","триста","четыреста","пятьсот","шестьсот","семьсот","восемьсот","девятьсот"]
SCALES = [["","",""],["тысяча","тысячи","тысяч"],["миллион","миллиона","миллионов"]]


def integer_words(n):
    if n > 999999999:
        return text(n)
    if n == 0:
        return "ноль"
    groups, i = [], 0
    while n:
        a, n = n % 1000, n // 1000
        if a:
            b, z = a % 100, a % 10
            unit = "одна" if i == 1 and z == 1 else "две" if i == 1 and z == 2 else ONES[z]
            part = [HUNDREDS[a // 100], TEENS[b-10] if 10 <= b < 20 else TENS[b//10],
                    "" if 10 <= b < 20 else unit,
                    SCALES[i][2 if 11 <= b <= 14 else 0 if z == 1 else 1 if 2 <= z <= 4 else 2]]
            groups.insert(0, " ".join(filter(None, part)))
        i += 1
    return " ".join(groups)


def words(value):
    n = number(text(value).replace(",", "."))
    if not math.isfinite(n):
        n = number(re.sub(r"\s", "", text(value)).replace(",", "."))
        n = n if math.isfinite(n) else 0
        return ("минус " if n < 0 else "") + integer_words(math.floor(abs(n)))
    whole = math.floor(abs(n))
    fraction = js_round((abs(n)-whole)*100)
    return ("минус " if n < 0 else "") + integer_words(whole) + (
        " целых " + integer_words(fraction) + " сотых" if fraction else "")


def list_rows(value):
    rows = value if isinstance(value, list) else re.split(r"\r\n?|\n|;", text(value))
    return [item for item in rows if item is not None and text(item).strip()]


def format_value(value, field=None):
    f = field or {}
    if not present(value):
        return ""
    if f.get("type") == "repeat":
        result = "\n".join(text(x).strip() for x in list_rows(value))
    elif isinstance(value, list):
        result = ", ".join(text(x) for x in value)
    elif f.get("type") == "date" and re.fullmatch(r"\d{4}-\d\d-\d\d", text(value)):
        result = ".".join(reversed(text(value).split("-")))
    elif f.get("type") in ("money", "percent"):
        n = number(re.sub(r"\s", "", text(value)).replace(",", "."))
        n = n if math.isfinite(n) else 0
        if f["type"] == "money":
            with localcontext() as ctx:
                ctx.prec = 330
                dec = Decimal(str(n)).quantize(Decimal(".01"), rounding=ROUND_HALF_UP)
            result = format(dec, ",.2f").rstrip("0").rstrip(".").replace(",", "\u00a0").replace(".", ",")+" сум"
        else:
            with localcontext() as ctx:
                ctx.prec = 330
                dec = Decimal.from_float(float(n)).quantize(Decimal(".01"), rounding=ROUND_HALF_UP)
                result = format(dec, ".2f").replace(".", ",")+"%"
    elif f.get("format") == "upper":
        result = text(value).upper()
    elif f.get("format") == "lower":
        result = text(value).lower()
    else:
        result = text(value)
    return morphology(result, f.get("gramCase")) if f.get("gramCase") else result


MARKERS = re.compile(r"\{\{([\s\S]*?)\}\}")
ENTITIES = {"&lt;":"<","&gt;":">","&amp;":"&","&quot;":'"',"&apos;":"'","&#39;":"'"}


def parse_template(body):
    root = []
    stack = [(root, "root", None)]
    pos = 0
    for m in MARKERS.finditer(body):
        current, kind, node = stack[-1]
        if m.start() > pos:
            current.append(("text", body[pos:m.start()]))
        token = re.sub(r"&(?:lt|gt|amp|quot|apos|#39);", lambda match: ENTITIES[match[0]], m[1].strip())
        if token.startswith(("#if ", "#each ")):
            block_kind, expr = ("if", token[4:].strip()) if token.startswith("#if ") else ("each", token[6:].strip())
            n = (block_kind, expr, [], [])
            current.append(n)
            if len(stack) >= 24:
                raise EngineError("Слишком большая вложенность")
            stack.append((n[2], block_kind, n))
        elif token == "else" and kind == "if":
            stack[-1] = (node[3], kind, node)
        elif token in ("/if", "/each"):
            if kind != token[1:]:
                raise EngineError("Неверное закрытие блока")
            stack.pop()
        else:
            current.append(("variable",token))
        pos = m.end()
    if len(stack) != 1:
        raise EngineError("Незакрытый блок")
    if pos < len(body):
        root.append(("text",body[pos:]))
    return root


def render(body, fields, answers, values=None):
    """Generate text with the same variable/condition/repetition syntax as the browser."""
    body = text(body)
    mapping = {f["key"]:f for f in fields}
    scope = computed(fields, answers) if values is None else values
    try:
        tree = parse_template(body)
    except EngineError:
        # Preserve the previous preview behavior for malformed templates.
        return body
    steps = 0
    result_size = 0
    def nodes(lst, v):
        nonlocal steps,result_size
        result = []
        for n in lst:
            steps += 1
            if steps > 100_000:
                raise EngineError("Документ слишком сложен для генерации")
            kind, data = n[:2]
            if kind == "text":
                result.append(data)
                result_size += len(data)
            elif kind == "if":
                result.append(nodes(n[2] if condition(data,v) else n[3],v))
            elif kind == "each":
                x = v.get(data)
                arr = list_rows(x)
                parts = []
                for i,item in enumerate(arr[:200],1):
                    expanded = dict(v)
                    expanded.update(item=json.dumps(item,ensure_ascii=False,separators=(",",":")) if isinstance(item,(dict,list)) else text(item).strip(),index=i)
                    if isinstance(item,dict):
                        expanded.update(item)
                    parts.append(nodes(n[2],expanded))
                result.append("\n".join(parts))
                result_size += max(0,len(parts)-1)
            else:
                parts = data.split("|")
                key,fmt = parts[0],parts[1] if len(parts)>1 else ""
                f=mapping.get(key); a=v.get(key)
                if f and not visible(f,v):
                    s=""
                elif not present(a):
                    s="〔"+text((f or {}).get("label") or key)+"〕"
                elif fmt=="words":
                    s=words(a)
                elif fmt in ("gen","dat"):
                    s=morphology(a,fmt)
                else:
                    s=format_value(a,f)
                    s=s.upper() if fmt=="upper" else s.lower() if fmt=="lower" else s
                result.append(s)
                result_size += len(s)
            if result_size > 2_500_000:
                raise EngineError("Сформированный документ слишком большой")
        return "".join(result)
    return nodes(tree,scope)
