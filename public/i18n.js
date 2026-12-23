/* Russian by default. UI text only; preserve option values and document content. */
(function(){
const LANGS={ru:'Русский',en:'English',uz:'O‘zbekcha'};
let language=localStorage.getItem('doko-ui-language')||'ru';if(!LANGS[language])language='ru';
const rows=`
Завершен|Completed|Yakunlandi
Завершенные|Completed|Yakunlangan
Завершение согласования (демо)|Complete approval (demo)|Kelishuvni yakunlash (demo)
Имитировать согласование|Simulate approval|Kelishuvni sinash
Завершить согласование|Complete approval|Kelishuvni yakunlash
Номер согласованного документа|Approved document number|Kelishilgan hujjat raqami
Защищенная редакция|Protected revision|Himoyalangan tahrir
Согласование завершено|Approval completed|Kelishuv yakunlandi
Передача на подписание|Delivery for signing|Imzolash uchun yuborish
Передан на подписание (демо)|Sent for signing (demo)|Imzolashga yuborildi (demo)
Ошибка передачи на подписание|Signing delivery failed|Imzolashga yuborishda xato
Результат передачи на подписание неизвестен|Signing delivery status unknown|Imzolashga yuborish natijasi noma’lum
Повторить передачу|Retry submission|Qayta yuborish
Сверить передачу|Reconcile submission|Yuborishni tekshirish
Проверить целостность|Verify integrity|Butunlikni tekshirish
Целостность согласованной редакции подтверждена|Approved revision integrity verified|Kelishilgan tahrir butunligi tasdiqlandi
Редактирование заблокировано. Подписание выполняется во внешней системе.|Editing is locked. Signing takes place in the external system.|Tahrirlash bloklangan. Imzolash tashqi tizimda amalga oshiriladi.
На доработке|Returned for revision|Qayta ishlashda
Повторно передать|Resubmit|Qayta yuborish
Возврат на доработку (демо)|Return for revision (demo)|Qayta ishlashga qaytarish (demo)
Вернуть на доработку|Return for revision|Qayta ishlashga qaytarish
Замечания согласующего|Reviewer comments|Kelishuvchi izohlari
Согласующий|Reviewer|Kelishuvchi
Возврат документов (демо)|Document returns (demo)|Hujjatlarni qaytarish (demo)
Имитировать возврат|Simulate return|Qaytarishni sinash
Сверить результат|Reconcile result|Natijani tekshirish
История передачи|Submission history|Yuborish tarixi
Возврат на доработку|Returned for revision|Qayta ishlashga qaytarildi
Повторная передача|Resubmission|Qayta yuborish
Сверка передачи|Submission reconciliation|Yuborishni tekshirish
Отметки о печати в Oracle (демо)|Oracle print records (demo)|Oracle chop etish belgilari (demo)
История печати|Print history|Chop etish tarixi
Печать|Print|Chop etish
Подтверждение печати|Print confirmation|Chop etishni tasdiqlash
Подтвердить печать|Confirm printing|Chop etishni tasdiqlash
Не распечатан|Not printed|Chop etilmadi
Печать не подтверждена|Printing not confirmed|Chop etish tasdiqlanmadi
Ожидает подтверждения печати|Awaiting print confirmation|Chop etish tasdig‘i kutilmoqda
Отметка создана (демо)|Record created (demo)|Belgi yaratildi (demo)
Ошибка передачи отметки|Print record delivery failed|Belgi yuborishda xato
Требуется сверка|Reconciliation required|Tekshirish talab etiladi
Отметка не передана|Record not sent|Belgi yuborilmadi
Сверить отметку|Reconcile print record|Chop etish belgisini tekshirish
Повторить отметку|Retry print record|Belgini qayta yuborish
Отметка Oracle|Oracle record|Oracle belgisi
Кто распечатал|Printed by|Chop etgan foydalanuvchi
Подтверждено|Confirmed at|Tasdiqlangan vaqt
Запросить доступ в IDM|Request access in IDM|IDM orqali ruxsat so‘rash
Выйти из Doko|Sign out of Doko|Doko tizimidan chiqish
Вход через ADFS. Заявки на права оформляются в IDM. Роли в этом разделе используются только для демонстрации.|Sign in through ADFS and request access in IDM. Roles in this section are for demonstration only.|ADFS orqali kiring va IDM orqali ruxsat so‘rang. Bu bo‘limdagi rollar faqat namoyish uchun.
Вычисляемое поле|Calculated field|Hisoblanadigan maydon
＋ Вычисляемое поле|＋ Calculated field|＋ Hisoblanadigan maydon
Добавить вычисляемое поле|Add calculated field|Hisoblanadigan maydon qo‘shish
Настроить вычисляемое поле|Configure calculated field|Hisoblanadigan maydonni sozlash
Настроить формулу|Edit formula|Formulani sozlash
Формула вычисления|Calculation formula|Hisoblash formulasi
Доступные числовые поля. Нажмите на ключ, чтобы добавить его в формулу.|Available numeric fields. Click a key to insert it into the formula.|Mavjud sonli maydonlar. Kalitni formulaga qo‘shish uchun bosing.
Нет числовых полей. Можно указать константу или создать числовые поля в исходном документе.|No numeric fields. Enter a constant or create numeric fields in the source document.|Sonli maydonlar yo‘q. Konstanta kiriting yoki asl hujjatda sonli maydonlar yarating.
Операции: +, −, *, /, %. Функции: ROUND, SUM, MIN, MAX, ABS, IF.|Operators: +, −, *, /, %. Functions: ROUND, SUM, MIN, MAX, ABS, IF.|Amallar: +, −, *, /, %. Funksiyalar: ROUND, SUM, MIN, MAX, ABS, IF.
Предпросмотр результата|Result preview|Natijani oldindan ko‘rish
Введите формулу|Enter formula|Formulani kiriting
Заполните исходные поля для расчёта|Complete the source fields to calculate the result|Hisoblash uchun boshlang‘ich maydonlarni to‘ldiring
Проверьте формулу и исходные значения|Check formula and source values|Formulani va boshlang‘ich qiymatlarni tekshiring
Формула должна возвращать число|The formula must return a number|Formula son qaytarishi kerak
Результат появится в анкете и в конце основного документа. Исходный шаблон не меняется.|The result appears in the form and at the end of the main document. The source template is unchanged.|Natija anketa va asosiy hujjat oxirida chiqadi. Asl shablon o‘zgarmaydi.
Вычисляемое поле сохранено|Calculated field saved|Hisoblanadigan maydon saqlandi
Циклическая ссылка в формуле|Circular formula reference|Formulada siklik havola
Введите формулу длиной до 500 символов|Enter a formula up to 500 characters|500 belgigacha formula kiriting
Введите корректное название поля|Enter a valid field name|To‘g‘ri maydon nomini kiriting

Свернуть|Collapse|Yig‘ish
Свернуть верхнюю панель|Collapse top panel|Yuqori panelni yig‘ish
Развернуть верхнюю панель|Expand top panel|Yuqori panelni ochish
⌄ Развернуть панели|⌄ Expand panels|⌄ Panellarni ochish
База формулировок|Clause library|Ifodalar bazasi
Формулировки|Clauses|Ifodalar
Часто используемые формулировки отображаются первыми. Вставка не изменяет исходный шаблон.|Frequently used clauses appear first. Insertion does not change the source template.|Ko‘p ishlatiladigan ifodalar birinchi ko‘rsatiladi. Kiritish asl shablonni o‘zgartirmaydi.
Поиск формулировок|Search clauses|Ifodalarni qidirish
Поиск по названию, тексту или категории|Search by name, text or category|Nom, matn yoki toifa bo‘yicha qidirish
Формулировки не найдены|No clauses found|Ifodalar topilmadi
Использовать|Use|Foydalanish
Использовать формулировку|Use clause|Ifodadan foydalanish
Назад к формулировкам|Back to clauses|Ifodalarga qaytish
Куда добавить|Where to add|Qayerga qo‘shish
В конец основного документа|End of the main document|Asosiy hujjat oxiriga
Текст формулировки|Clause text|Ifoda matni
Текст добавится только в текущий драфт. При изменении оригинала ранее созданные переводы потребуют обновления.|The text is added to the current draft only. Changing the original requires refreshing existing translations.|Matn faqat joriy loyihaga qo‘shiladi. Asl matn o‘zgarsa, avvalgi tarjimalarni yangilash kerak.
Добавить в драфт|Add to draft|Loyihaga qo‘shish
Формулировка добавлена в драфт|Clause added to draft|Ifoda loyihaga qo‘shildi
Введите текст формулировки|Enter clause text|Ifoda matnini kiriting
Поле недоступно|Field unavailable|Maydon mavjud emas
Формулировка превышает допустимую длину поля|Clause exceeds the field length limit|Ifoda maydon uzunligi chegarasidan oshdi

＋ Добавить формулировку|＋ Add clause|＋ Ifoda qo‘shish
Добавить формулировку|Add clause|Ifoda qo‘shish
Формулировка будет передана на рассмотрение эксперту.|The clause will be submitted for expert review.|Ifoda ekspert ko‘rib chiqishi uchun yuboriladi.
Укажите название, категорию и текст формулировки|Enter a title, category and clause text|Ifoda nomi, toifasi va matnini kiriting
В документе нет полей для заполнения. Драфт готов к выгрузке.|There are no fields to complete. The draft is ready for export.|To‘ldiriladigan maydonlar yo‘q. Loyiha eksportga tayyor.
Драфт создан|Draft created|Loyiha yaratildi
Из документа|From document|Hujjatdan

Свернуть ленту|Collapse ribbon|Tasmani yig‘ish
Развернуть ленту|Expand ribbon|Tasmani ochish
Скрыть анкету|Hide form|Anketani yashirish
Показать анкету|Show form|Anketani ko‘rsatish
Расширить|Expand workspace|Ish maydonini kengaytirish
Обычный вид|Normal view|Oddiy ko‘rinish
По ширине|Fit width|Eniga moslash
Обзор|Overview|Umumiy ko‘rinish
Шаблоны|Templates|Shablonlar
Мои драфты|My drafts|Mening loyihalarim
Хранилище|Repository|Hujjatlar ombori
Библиотека формулировок|Clause library|Ifodalar kutubxonasi
AI-помощник|AI assistant|AI yordamchisi
Интеграции|Integrations|Integratsiyalar
Статистика|Statistics|Statistika
Пользователи|Users|Foydalanuvchilar
Журнал действий|Audit log|Amallar jurnali
Настройки|Settings|Sozlamalar
Корзина|Recycle bin|Savat
Рабочее пространство|Workspace|Ish maydoni
Управление|Management|Boshqaruv
Файлы|Files|Fayllar
Пользователь|User|Foydalanuvchi
Эксперт|Expert|Ekspert
Администратор|Administrator|Administrator
Демонстрационная роль|Demo role|Demo rol
Демо-пользователь|Demo user|Demo foydalanuvchi
Демо-эксперт|Demo expert|Demo ekspert
Демо-администратор|Demo administrator|Demo administrator
Уведомления|Notifications|Bildirishnomalar
Doko · рабочее пространство|Doko · workspace|Doko · ish maydoni
Только тестовые данные.|Test data only.|Faqat sinov ma’lumotlari.
Проверка серверного хранилища…|Checking server storage…|Server xotirasi tekshirilmoqda…
Локальный сервер PostgreSQL · рабочее пространство|Local PostgreSQL server · workspace|Mahalliy PostgreSQL serveri · ish maydoni
Синхронизация…|Synchronizing…|Sinxronlanmoqda…
Офлайн · сохранено в браузере|Offline · saved in browser|Oflayn · brauzerda saqlandi
Локальный режим · сервер недоступен|Local mode · server unavailable|Mahalliy rejim · server mavjud emas
Единое пространство подготовки договоров и доверенностей|Unified workspace for contracts and powers of attorney|Shartnomalar va ishonchnomalarni tayyorlash uchun yagona ish maydoni
РАБОЧЕЕ ПРОСТРАНСТВО · DOKO|DOCUMENT WORKSPACE · DOKO|ISH MAYDONI · DOKO
Подготовьте документ без ручной разметки|Prepare a document without manual formatting|Hujjatni qo‘lda formatlamasdan tayyorlang
Выберите опубликованный шаблон, заполните анкету и передайте готовый драфт в корпоративную систему. Или создайте свой документ.|Choose a published template, complete the form and submit the draft to the corporate system. Or create your own document.|Nashr etilgan shablonni tanlang, anketani to‘ldiring va loyihani korporativ tizimga yuboring. Yoki o‘z hujjatingizni yarating.
Открыть каталог шаблонов|Open template catalog|Shablonlar katalogini ochish
Опубликованные шаблоны|Published templates|Nashr etilgan shablonlar
Передано|Submitted|Yuborilgan
Формулировки|Clauses|Ifodalar
Популярные шаблоны|Popular templates|Ommabop shablonlar
Все шаблоны|All templates|Barcha shablonlar
Опубликован|Published|Nashr etilgan
Опубликованные|Published|Nashr etilgan
Неопубликованные|Unpublished|Nashr etilmagan
Черновик шаблона|Template draft|Shablon loyihasi
Договор|Contract|Shartnoma
Договоры|Contracts|Shartnomalar
Доверенность|Power of attorney|Ishonchnoma
Доверенности|Powers of attorney|Ishonchnomalar
Иной документ|Other document|Boshqa hujjat
Договор оказания услуг|Service agreement|Xizmat ko‘rsatish shartnomasi
Доверенность на представление интересов|Power of attorney for representation|Vakillik ishonchnomasi
Соглашение о конфиденциальности|Non-disclosure agreement|Maxfiylik to‘g‘risidagi kelishuv
Дополнительное соглашение|Addendum|Qo‘shimcha kelishuv
Акт оказанных услуг|Service acceptance certificate|Xizmatlar dalolatnomasi
Типовой договор с расчётом НДС, условиями оплаты и реквизитами MDM.|Standard agreement with VAT calculation, payment terms and MDM details.|QQS hisob-kitobi, to‘lov shartlari va MDM rekvizitlari bilan namunaviy shartnoma.
Формирование доверенности с передачей служебной записки в BPM.|Generate a power of attorney and submit a memo to BPM.|Ishonchnoma tayyorlash va BPM tizimiga xizmat xatini yuborish.
Драфт NDA с реквизитами сторон.|Draft NDA with party details.|Tomonlar rekvizitlari bilan NDA loyihasi.
Шаблон на этапе подготовки.|Template in preparation.|Tayyorlanayotgan shablon.
Создать драфт|Create draft|Loyiha yaratish
Редактировать|Edit|Tahrirlash
Недавние документы|Recent documents|So‘nggi hujjatlar
Все драфты|All drafts|Barcha loyihalar
Пока нет документов|No documents yet|Hozircha hujjatlar yo‘q
Создайте первый драфт по шаблону.|Create your first draft from a template.|Shablondan birinchi loyihani yarating.
Выбрать шаблон|Choose template|Shablonni tanlash
＋ Новый документ|＋ New document|＋ Yangi hujjat
＋ Создать шаблон|＋ Create template|＋ Shablon yaratish
Каталог интерактивных шаблонов и управление версиями|Interactive template catalog and version management|Interaktiv shablonlar katalogi va versiyalarni boshqarish
Найти шаблон по названию…|Find template by name…|Shablonni nomi bo‘yicha qidirish…
Шаблоны не найдены|No templates found|Shablonlar topilmadi
Измените фильтр или запрос.|Change the filter or query.|Filtr yoki so‘rovni o‘zgartiring.
Загрузить Word как шаблон|Upload Word as a template|Word faylini shablon sifatida yuklash
Создать шаблон из Word|Create template from Word|Word faylidan shablon yaratish
Загрузите DOCX, затем выделите текст и создайте поля анкеты. Импорт сохраняет основное оформление.|Upload a DOCX, select text, then create form fields. Import preserves basic formatting.|DOCX faylini yuklang, matnni belgilang va anketa maydonlarini yarating. Asosiy format saqlanadi.
Загрузить Word|Upload Word|Word yuklash
Название шаблона|Template name|Shablon nomi
Создать шаблон|Create template|Shablon yaratish
Роль Эксперт|Expert role|Ekspert roli
Для создания шаблона нужна демонстрационная роль «Эксперт». Переключить роль и открыть импорт?|The demo Expert role is required. Switch role and open import?|Shablon yaratish uchun demo Ekspert roli kerak. Rolni almashtirib importni ochasizmi?
Конструктор шаблона|Template builder|Shablon konstruktori
Управление текстом, схемой и анкетой|Manage document text, logic and form|Hujjat matni, sxema va anketani boshqarish
Сохранить и заполнить драфт|Save and complete draft|Saqlash va loyihani to‘ldirish
Сохранить шаблон и заполнить драфт|Save template and complete draft|Shablonni saqlash va loyihani to‘ldirish
Шаблон будет опубликован в каталоге, затем откроется анкета нового драфта.|The template will be published in the catalog, then the new draft form will open.|Shablon katalogda nashr etiladi va yangi loyiha anketasi ochiladi.
Сохранить версию|Save version|Versiyani saqlash
Снять с публикации|Unpublish|Nashrdan olish
Опубликовать|Publish|Nashr etish
Опубликовать шаблон|Publish template|Shablonni nashr etish
После публикации шаблон будет доступен сотрудникам для формирования драфта.|Once published, the template will be available to create drafts.|Nashrdan so‘ng shablon loyihalar yaratish uchun mavjud bo‘ladi.
Копировать|Duplicate|Nusxalash
В корзину|Move to bin|Savatga o‘tkazish
Шаблон|Template|Shablon
Автосохранение|Autosave|Avtomatik saqlash
Сохранено сейчас|Saved just now|Hozirgina saqlandi
Название|Name|Nomi
Тип документа|Document type|Hujjat turi
Описание|Description|Tavsif
Текст документа|Document text|Hujjat matni
Подготовка шаблона из Word|Prepare a template from Word|Word faylidan shablon tayyorlash
1. Загрузите Word. 2. Выделите заменяемый текст и создайте поле. 3. Сохраните и заполните драфт.|1. Upload Word. 2. Select the text to replace and create a field. 3. Save and complete the draft.|1. Word faylini yuklang. 2. Almashtiriladigan matnni belgilab, maydon yarating. 3. Saqlang va loyihani to‘ldiring.
Создать поле из выделения|Create field from selection|Belgilangan matndan maydon yaratish
Выделенный фрагмент будет заменён переменной. Сотрудник заполнит это поле в анкете.|The selected fragment will be replaced with a variable. The user will complete the field in the form.|Belgilangan matn o‘zgaruvchi bilan almashtiriladi. Xodim maydonni anketada to‘ldiradi.
Выделите в документе текст, который нужно заменить полем анкеты|Select the document text to replace with a form field|Hujjatda anketa maydoni bilan almashtiriladigan matnni belgilang
Вставить существующее поле|Insert existing field|Mavjud maydonni kiritish
Найти переменные в тексте|Detect variables in text|Matndagi o‘zgaruvchilarni topish
Создать поле|Create field|Maydon yaratish
Поле создано и вставлено в документ|Field created and inserted into the document|Maydon yaratildi va hujjatga kiritildi
Word загружен. Выделите текст для создания поля.|Word uploaded. Select text to create a field.|Word yuklandi. Maydon yaratish uchun matnni belgilang.
＋ Переменная|＋ Variable|＋ O‘zgaruvchi
Переменная|Variable|O‘zgaruvchi
Условие|Condition|Shart
Повтор|Repeat|Takrorlash
Формулировка|Clause|Ifoda
Импорт DOCX/TXT|Import DOCX/TXT|DOCX/TXT import qilish
Импорт Word / TXT|Import Word / TXT|Word / TXT import qilish
Импортировать|Import|Import qilish
Документ импортирован|Document imported|Hujjat import qilindi
Сохраняются основные стили текста, таблицы и встроенные изображения. Сложные макросы, поля Word, плавающие объекты и точное постраничное соответствие не поддерживаются.|Basic text styles, tables and embedded images are preserved. Complex macros, Word fields, floating objects and exact pagination are not supported.|Asosiy matn uslublari, jadvallar va rasmlar saqlanadi. Murakkab makroslar, Word maydonlari, suzuvchi obyektlar va aniq sahifalash qo‘llab-quvvatlanmaydi.
Разрешённая область|Editable region|Tahrirlanadigan soha
Расширенные поля|Advanced fields|Kengaytirilgan maydonlar
Стиль абзаца|Paragraph style|Abzats uslubi
Абзац|Paragraph|Abzats
Заголовок 1|Heading 1|Sarlavha 1
Заголовок 2|Heading 2|Sarlavha 2
Заголовок 3|Heading 3|Sarlavha 3
Цитата|Quote|Iqtibos
Шрифт|Font|Shrift
Размер шрифта|Font size|Shrift o‘lchami
Полужирный|Bold|Qalin
Курсив|Italic|Kursiv
Подчеркнуть|Underline|Tagiga chizish
Зачёркнутый|Strikethrough|Ustiga chizish
Цвет|Color|Rang
Слева|Left|Chapdan
По центру|Center|Markazda
Справа|Right|O‘ngdan
По ширине|Justify|Eniga tekislash
Маркированный список|Bulleted list|Belgili ro‘yxat
Нумерованный список|Numbered list|Raqamli ro‘yxat
Уменьшить отступ|Decrease indent|Chekinishni kamaytirish
Увеличить отступ|Increase indent|Chekinishni oshirish
Отменить|Undo|Bekor qilish
Повторить|Redo|Qaytarish
▦ Таблица|▦ Table|▦ Jadval
▧ Изображение|▧ Image|▧ Rasm
Макет|Layout|Maket
Оглавление|Table of contents|Mundarija
Примечание|Note|Izoh
Обработать текст|Process text|Matnni qayta ishlash
Редактор документа|Document editor|Hujjat muharriri
Изменения сохраняются автоматически. Поддерживаются переменные, условия и повторяющиеся блоки.|Changes are saved automatically. Variables, conditions and repeating blocks are supported.|O‘zgarishlar avtomatik saqlanadi. O‘zgaruvchilar, shartlar va takrorlanuvchi bloklar qo‘llab-quvvatlanadi.
Схема|Schema|Sxema
Тест|Test|Sinov
Пакет|Package|To‘plam
Версии|Versions|Versiyalar
Поля анкеты|Form fields|Anketa maydonlari
＋ Поле|＋ Field|＋ Maydon
Добавьте первое поле анкеты.|Add the first form field.|Birinchi anketa maydonini qo‘shing.
Вставить|Insert|Kiritish
Найти|Find|Topish
Вставить переменную в выбранное место|Insert variable at selection|O‘zgaruvchini tanlangan joyga kiritish
Новая переменная|New variable|Yangi o‘zgaruvchi
Настройка переменной|Variable settings|O‘zgaruvchi sozlamalari
Ключ (латиница)|Key (Latin characters)|Kalit (lotin harflari)
Ключ (латиница, без пробелов)|Key (Latin characters, no spaces)|Kalit (lotin harflari, bo‘shliqsiz)
Название поля|Field name|Maydon nomi
Тип|Type|Tur
Текст|Text|Matn
Число|Number|Son
Сумма|Amount|Summa
Дата|Date|Sana
Процент|Percentage|Foiz
Один вариант|Single choice|Bitta variant
Несколько вариантов|Multiple choices|Bir nechta variant
Список (строки)|List (lines)|Ro‘yxat (qatorlar)
Формула|Formula|Formula
Изображение (ссылка)|Image (link)|Rasm (havola)
Варианты через ; (для выбора)|Options separated by ; (for selection)|; bilan ajratilgan variantlar (tanlash uchun)
Формула, например IF(amount >= 100, amount*0.12, 0)|Formula, e.g. IF(amount >= 100, amount*0.12, 0)|Formula, masalan IF(amount >= 100, amount*0.12, 0)
Значение по умолчанию|Default value|Standart qiymat
Показывать, если (логическое выражение)|Show if (logical expression)|Agar (mantiqiy ifoda) bo‘lsa ko‘rsatish
Обязательно, если|Required if|Agar bo‘lsa majburiy
Подсказка для сотрудника|User hint|Xodim uchun maslahat
Минимум|Minimum|Minimum
Максимум|Maximum|Maksimum
Максимум символов|Maximum characters|Belgilar maksimumi
Падеж (приближённо)|Grammatical case (approximate)|Kelishik (taxminiy)
Исходный|Original|Asl
Родительный|Genitive|Qaratqich
Дательный|Dative|Jo‘nalish
Регистр|Letter case|Harf registri
Без изменений|Unchanged|O‘zgarishsiz
ВЕРХНИЙ|UPPERCASE|KATTA HARFLAR
нижний|lowercase|kichik harflar
Справочник|Directory|Ma’lumotnoma
Нет|None|Yo‘q
Столбец справочника (номер с 1)|Directory column (1-based)|Ma’lumotnoma ustuni (1 dan)
Связи: ключ=номер столбца через ;|Links: key=column number separated by ;|Bog‘lanishlar: kalit=ustun raqami ; bilan ajratiladi
Обязательное поле|Required field|Majburiy maydon
Языковые версии документа|Document language versions|Hujjatning til versiyalari
Один набор полей анкеты для всех языковых версий. Переводы добавляются ниже оригинала.|One set of form fields for all language versions. Translations are added below the original.|Barcha til versiyalari uchun bitta anketa. Tarjimalar asl matn ostiga qo‘shiladi.
Язык оригинала|Original language|Asl matn tili
Перевести · Русский|Translate · Russian|Tarjima · Ruscha
Перевести · English|Translate · English|Tarjima · Inglizcha
Перевести · O‘zbekcha|Translate · Uzbek|Tarjima · O‘zbekcha
Перевод сохранён|Translation saved|Tarjima saqlandi
Требуется обновление|Update required|Yangilash kerak
Редактировать перевод|Edit translation|Tarjimani tahrirlash
Перевод документа|Document translation|Hujjat tarjimasi
Исходный текст|Source text|Asl matn
Переведённый текст|Translated text|Tarjima matni
Переменные и условия:|Variables and conditions:|O‘zgaruvchilar va shartlar:
Введите перевод исходного текста. Все переменные и условия должны остаться без изменений.|Enter the translation. Keep all variables and conditions unchanged.|Tarjimani kiriting. Barcha o‘zgaruvchilar va shartlarni o‘zgarishsiz qoldiring.
Автоматический перевод произвольного документа требует подключения сервиса перевода. Вставьте готовый перевод; система проверит общие переменные.|Automatic translation of arbitrary documents requires a translation service. Paste a prepared translation; the system will validate shared variables.|Ixtiyoriy hujjatni avtomatik tarjima qilish uchun tarjima xizmati kerak. Tayyor tarjimani kiriting; tizim umumiy o‘zgaruvchilarni tekshiradi.
Сохранить перевод|Save translation|Tarjimani saqlash
Перевод добавлен ниже исходного текста|Translation added below the source text|Tarjima asl matn ostiga qo‘shildi
Удалить языковую версию|Delete language version|Til versiyasini o‘chirish
Исходный текст и поля анкеты сохранятся.|Source text and form fields will be preserved.|Asl matn va anketa maydonlari saqlanadi.
Автоматический перевод|Automatic translation|Avtomatik tarjima
Перевести|Translate|Tarjima qilish
Сохранить|Save|Saqlash
Создать|Create|Yaratish
Удалить|Delete|O‘chirish
Закрыть|Close|Yopish
Подтвердить|Confirm|Tasdiqlash
Отмена|Cancel|Bekor qilish
Восстановить|Restore|Tiklash
Формирование драфта|Draft generation|Loyiha yaratish
Редактируемая копия|Editable copy|Tahrirlanadigan nusxa
Передать драфт|Submit draft|Loyihani yuborish
Заполнение анкеты|Complete form|Anketani to‘ldirish
Передача|Submission|Yuborish
На заполнении|In progress|To‘ldirilmoqda
Драфт готов|Draft ready|Loyiha tayyor
Это демонстрационный драфт. Интеграции выполняются на тестовых данных, без отправки во внешние системы.|This is a demo draft. Integrations use test data without sending to external systems.|Bu demo loyiha. Integratsiyalar tashqi tizimlarga yubormasdan sinov ma’lumotlarida ishlaydi.
Предпросмотр документа|Document preview|Hujjatni ko‘rish
Предпросмотр|Preview|Oldindan ko‘rish
PDF / Печать|PDF / Print|PDF / Chop etish
Пакет ZIP|ZIP package|ZIP to‘plam
Анкета|Form|Anketa
Заполнение|Completion|To‘ldirish
Обязательные поля заполнены|Required fields completed|Majburiy maydonlar to‘ldirilgan
Тест: обязательные поля заполнены|Test: required fields completed|Sinov: majburiy maydonlar to‘ldirilgan
Поставщик из MDM (демо)|MDM supplier (demo)|MDM yetkazib beruvchisi (demo)
Выбрать поставщика|Select supplier|Yetkazib beruvchini tanlash
Нет в справочнике — ручной ввод|Not in directory — manual entry|Ma’lumotnomada yo‘q — qo‘lda kiritish
При отсутствии поставщика заполните реквизиты вручную.|If the supplier is missing, enter details manually.|Yetkazib beruvchi yo‘q bo‘lsa, rekvizitlarni qo‘lda kiriting.
Наименование поставщика|Supplier name|Yetkazib beruvchi nomi
ИНН|Tax ID|STIR
Юридический адрес|Registered address|Yuridik manzil
Адрес|Address|Manzil
Предмет договора|Subject of agreement|Shartnoma predmeti
Сумма без НДС|Amount excluding VAT|QQSsiz summa
НДС, %|VAT, %|QQS, %
Итоговая сумма|Total amount|Umumiy summa
Дата договора|Agreement date|Shartnoma sanasi
Порядок оплаты|Payment terms|To‘lov tartibi
Предоплата|Prepayment|Oldindan to‘lov
Постоплата|Postpayment|Keyin to‘lov
Перечень услуг (по одной на строку)|List of services (one per line)|Xizmatlar ro‘yxati (har qatorda bittadan)
Каждый элемент с новой строки|Each item on a new line|Har bir element yangi qatorda
Введите значение|Enter value|Qiymat kiriting
Вычисляется автоматически|Calculated automatically|Avtomatik hisoblanadi
Выберите вариант|Select an option|Variantni tanlang
История версий|Version history|Versiyalar tarixi
Комментарии|Comments|Izohlar
Рецензирование и комментарии|Review and comments|Ko‘rib chiqish va izohlar
Комментариев пока нет.|No comments yet.|Hozircha izohlar yo‘q.
Новый комментарий|New comment|Yangi izoh
Добавить|Add|Qo‘shish
Ответить|Reply|Javob berish
Решено|Resolve|Hal qilindi
Открыть снова|Reopen|Qayta ochish
Открыт|Open|Ochiq
Решён|Resolved|Hal qilingan
ФИО инициатора|Initiator’s full name|Tashabbuskor F.I.Sh.
Паспортные данные инициатора|Initiator’s passport details|Tashabbuskor pasport ma’lumotlari
ФИО подписанта|Signatory’s full name|Imzolovchi F.I.Sh.
Должность подписанта|Signatory position|Imzolovchi lavozimi
ФИО представителя|Representative’s full name|Vakil F.I.Sh.
Полномочия|Authority|Vakolatlar
Действует до|Valid until|Amal qilish muddati
Контрагент|Counterparty|Kontragent
Получить данные из Oracle (демо)|Get data from Oracle (demo)|Oracle ma’lumotlarini olish (demo)
Получить данные сотрудников из Oracle (демо)|Get employee details from Oracle (demo)|Oracle dan xodim ma’lumotlarini olish (demo)
Подготовка, сохранение и передача документов|Prepare, save and submit documents|Hujjatlarni tayyorlash, saqlash va yuborish
Поиск по названию или содержимому|Search by name or content|Nomi yoki mazmuni bo‘yicha qidirish
Все статусы|All statuses|Barcha holatlar
Переданные|Submitted|Yuborilgan
Локальные|Local|Mahalliy
Наименование|Name|Nomi
Статус|Status|Holat
Изменён|Modified|O‘zgartirilgan
Действия|Actions|Amallar
Открыть|Open|Ochish
Ничего не найдено|Nothing found|Hech narsa topilmadi
Файловое пространство и папки|File workspace and folders|Fayllar va papkalar ish maydoni
＋ Загрузить файл|＋ Upload file|＋ Fayl yuklash
＋ Папка|＋ Folder|＋ Papka
Все папки|All folders|Barcha papkalar
Поиск по файлам и содержимому|Search files and content|Fayllar va mazmun bo‘yicha qidirish
Документ|Document|Hujjat
Документы|Documents|Hujjatlar
Новый документ|New document|Yangi hujjat
Создать шаблон из документа|Create template from document|Hujjatdan shablon yaratish
Документ останется в хранилище; будет создан отдельный шаблон для заполнения анкеты.|The document remains in the repository; a separate template will be created.|Hujjat omborda qoladi; anketa uchun alohida shablon yaratiladi.
Создать по шаблону|Create from template|Shablondan yaratish
Создать с нуля|Create from scratch|Noldan yaratish
Выберите способ создания:|Choose how to create:|Yaratish usulini tanlang:
Название нетипового документа|Custom document name|Nostandart hujjat nomi
Юридические формулировки для повторного использования|Reusable legal clauses|Qayta ishlatiladigan yuridik ifodalar
＋ Формулировка|＋ Clause|＋ Ifoda
Поиск по содержанию формулировок|Search clause content|Ifodalar mazmuni bo‘yicha qidirish
Конфиденциальность|Confidentiality|Maxfiylik
Форс-мажор|Force majeure|Fors-major
Порядок разрешения споров|Dispute resolution|Nizolarni hal qilish tartibi
Общие условия|General terms|Umumiy shartlar
Ответственность|Liability|Javobgarlik
Стандартная|Standard|Standart
На рассмотрении|Under review|Ko‘rib chiqilmoqda
Обработка и анализ юридических текстов|Process and analyze legal texts|Yuridik matnlarni qayta ishlash va tahlil qilish
Текст для обработки|Text to process|Qayta ishlanadigan matn
Команда|Command|Buyruq
Резюмировать|Summarize|Xulosa qilish
Сократить|Shorten|Qisqartirish
Извлечь реквизиты|Extract details|Rekvizitlarni ajratish
Сравнить документы|Compare documents|Hujjatlarni solishtirish
Создать заготовку договора|Create agreement outline|Shartnoma andozasini yaratish
Проверить наличие разделов|Check sections|Bo‘limlar mavjudligini tekshirish
Выполнить локально|Run locally|Mahalliy bajarish
Результат|Result|Natija
Скопировать|Copy|Nusxalash
Сохранить как документ|Save as document|Hujjat sifatida saqlash
Сценарии обработки|Processing scenarios|Qayta ishlash ssenariylari
Применить|Apply|Qo‘llash
Корпоративные системы и журнал демонстрационных операций|Corporate systems and demo operation log|Korporativ tizimlar va demo amallar jurnali
Модель обмена соответствует SRS: Oracle получает PDF-драфт договора, BPM — драфт доверенности. Реальных вызовов API нет.|Exchange matches the SRS: Oracle receives the contract PDF draft, BPM receives the power of attorney draft. No real API calls.|Almashinuv SRSga mos: Oracle shartnoma PDF loyihasini, BPM ishonchnoma loyihasini oladi. Haqiqiy API chaqiruvlari yo‘q.
Операции передачи|Submission operations|Yuborish amallari
Операций ещё нет|No operations yet|Hozircha amallar yo‘q
Передайте драфт договора или доверенности.|Submit a contract or power of attorney draft.|Shartnoma yoki ishonchnoma loyihasini yuboring.
Контракты интеграций|Integration contracts|Integratsiya kontraktlari
API не подключён|API not connected|API ulanmagan
API генерации Doko|Doko generation API|Doko generatsiya API
Успех|Success|Muvaffaqiyat
Отказ|Failure|Rad etish
Неизвестный результат|Unknown result|Noma’lum natija
Результат тестового вызова|Test call result|Sinov chaqiruvi natijasi
Показатели текущего демонстрационного пространства|Current demo workspace metrics|Joriy demo ish maydoni ko‘rsatkichlari
Шаблонов|Templates|Shablonlar
Драфтов|Drafts|Loyihalar
Успешных передач|Successful submissions|Muvaffaqiyatli yuborishlar
Доля переданных|Submission share|Yuborilgan ulushi
Документы по типу|Documents by type|Hujjatlar turlari bo‘yicha
Недавние действия|Recent activity|So‘nggi amallar
Аналитика подготовки и передачи|Preparation and submission analytics|Tayyorlash va yuborish tahlili
Скачать отчёт CSV|Download CSV report|CSV hisobotni yuklab olish
Все авторы|All authors|Barcha mualliflar
Драфтов за период|Drafts in period|Davrdagi loyihalar
Успешно|Successful|Muvaffaqiyatli
Ошибка|Error|Xato
Неизвестно|Unknown|Noma’lum
Среднее время до передачи|Average time to submission|Yuborishgacha o‘rtacha vaqt
Использование шаблонов|Template usage|Shablonlardan foydalanish
Драфты|Drafts|Loyihalar
Успешно передано|Successfully submitted|Muvaffaqiyatli yuborildi
Настройка демонстрационной ролевой модели и лицензий|Configure demo roles and licenses|Demo rollar va litsenziyalarni sozlash
＋ Пользователь|＋ User|＋ Foydalanuvchi
Найти пользователя|Find user|Foydalanuvchini topish
Имя|Name|Ism
Логин|Login|Login
Роль|Role|Rol
Лицензия|License|Litsenziya
Активен|Active|Faol
Отключён|Disabled|O‘chirilgan
Генерация|Generation|Generatsiya
Конструктор|Builder|Konstruktor
Администрирование|Administration|Administratsiya
Группы пользователей|User groups|Foydalanuvchilar guruhlari
＋ Группа|＋ Group|＋ Guruh
Группа|Group|Guruh
Участники|Members|A’zolar
Настроить|Configure|Sozlash
Дополнительные роли|Custom roles|Qo‘shimcha rollar
＋ Роль|＋ Role|＋ Rol
Нет дополнительных ролей|No custom roles|Qo‘shimcha rollar yo‘q
Создайте роль на базе стандартного набора полномочий.|Create a role based on standard permissions.|Standart vakolatlar asosida rol yarating.
История действий в текущем браузере|Activity history in this browser|Ushbu brauzerdagi amallar tarixi
Выгрузить CSV|Export CSV|CSV eksport qilish
Поиск по действию или пользователю|Search action or user|Amal yoki foydalanuvchi bo‘yicha qidirish
Время|Time|Vaqt
Действие|Action|Amal
Объект|Object|Obyekt
Журнал пуст|Audit log is empty|Jurnal bo‘sh
Справочники и демонстрационные параметры|Directories and demo settings|Ma’lumotnomalar va demo sozlamalar
Данные приложения|Application data|Ilova ma’lumotlari
Резервная копия локального демонстрационного пространства.|Backup of the local demo workspace.|Mahalliy demo ish maydoni zaxira nusxasi.
Экспорт JSON|Export JSON|JSON eksport qilish
Уведомлять о событиях|Notify about events|Voqealar haqida xabar berish
Справочник поставщиков|Supplier directory|Yetkazib beruvchilar ma’lumotnomasi
＋ Поставщик|＋ Supplier|＋ Yetkazib beruvchi
Настраиваемые справочники|Custom directories|Sozlanadigan ma’lumotnomalar
＋ Справочник|＋ Directory|＋ Ma’lumotnoma
Справочник MDM (демо)|MDM directory (demo)|MDM ma’lumotnomasi (demo)
Восстановление удалённых файлов и шаблонов|Restore deleted files and templates|O‘chirilgan fayl va shablonlarni tiklash
Корзина пуста|Recycle bin is empty|Savat bo‘sh
Удалить навсегда|Delete permanently|Butunlay o‘chirish
Поиск…|Search…|Qidirish…
Нет доступа|Access denied|Kirish taqiqlangan
Недостаточно прав|Insufficient permissions|Huquqlar yetarli emas
Документ не найден|Document not found|Hujjat topilmadi
Версия сохранена|Version saved|Versiya saqlandi
Драфт сохранён|Draft saved|Loyiha saqlandi
Шаблон опубликован|Template published|Shablon nashr etildi
Текст примечания|Note text|Izoh matni
Вставить таблицу|Insert table|Jadval kiritish
Строки|Rows|Qatorlar
Столбцы|Columns|Ustunlar
Вставить изображение|Insert image|Rasm kiritish
Макет документа|Document layout|Hujjat maketi
Ориентация|Orientation|Yo‘nalish
Книжная|Portrait|Portret
Альбомная|Landscape|Albom
Поля, мм|Margins, mm|Hoshiyalar, mm
Верхний колонтитул|Header|Yuqori kolontitul
Нижний колонтитул|Footer|Pastki kolontitul
Дерево схемы|Schema tree|Sxema daraxti
Выберите поле для настройки. Логические блоки расположены непосредственно в документе.|Select a field to configure. Logic blocks are placed in the document.|Sozlash uchun maydonni tanlang. Mantiqiy bloklar hujjatda joylashgan.
Вложенное условие|Nested condition|Ichma-ich shart
Текст при выполнении|Text when true|Shart bajarilgandagi matn
Текст иначе|Text otherwise|Aks holdagi matn
Повторяющийся блок|Repeating block|Takrorlanuvchi blok
Поле списка|List field|Ro‘yxat maydoni
Текст одной строки|Single line text|Bir qator matni
Выберите формулировку|Choose clause|Ifodani tanlash
Вставить формулировку|Insert clause|Ifodani kiritish
Одна анкета формирует несколько документов с общими переменными.|One form generates several documents with shared variables.|Bitta anketa umumiy o‘zgaruvchilar bilan bir nechta hujjat yaratadi.
＋ Добавить документ|＋ Add document|＋ Hujjat qo‘shish
История пока пуста|No version history yet|Versiyalar tarixi hozircha bo‘sh
Сохраните версию, чтобы её восстановить.|Save a version to restore it later.|Keyin tiklash uchun versiyani saqlang.
Файл|File|Fayl
Главная|Home|Asosiy
Вставка|Insert|Kiritish
Макет|Layout|Maket
Рецензирование|Review|Ko‘rib chiqish
Разметка|Markup|Belgilash
Тест анкеты|Test form|Anketani sinash
Разметка документа|Document markup|Hujjatni belgilash
＋ Новое поле|＋ New field|＋ Yangi maydon
Вставить поле|Insert field|Maydon kiritish
Показать ключи|Show keys|Kalitlarni ko‘rsatish
Показать метки|Show markers|Belgilarni ko‘rsatish
Из выделения|From selection|Tanlangan matndan
Загрузить Word и разметить|Upload and mark up Word|Word yuklash va belgilash
Создать интерактивный шаблон Word|Create interactive Word template|Interaktiv Word shablonini yaratish
Загрузите DOCX, выделите текст и превратите его в поля анкеты.|Upload DOCX, select text and turn it into form fields.|DOCX yuklang, matnni tanlang va anketa maydonlariga aylantiring.
Разметить шаблон|Mark up template|Shablonni belgilash
＋ Создать поле из выделения|＋ Create field from selection|＋ Tanlovdan maydon yaratish
＋ Вставить поле в курсор|＋ Insert field at cursor|＋ Kursor joyiga maydon qo‘shish
Выделите текст в документе или установите курсор.|Select document text or place the cursor.|Hujjat matnini tanlang yoki kursorni joylashtiring.
Нажмите выделенное поле в тексте, чтобы перейти к нему в анкете.|Click a highlighted field to find its form input.|Anketadagi maydonga o‘tish uchun matndagi belgini bosing.
Найти поле…|Find a field…|Maydonni topish…
＋ Сделать полем|＋ Make field|＋ Maydon yaratish
Показать в тексте|Locate in text|Matnda ko‘rsatish
Масштаб|Zoom|Masshtab
Лист A4|A4 sheet|A4 varaq
Поля и ориентация|Margins and orientation|Hoshiyalar va yo‘nalish
Поля заполняются из анкеты|Fields are populated from the form|Maydonlar anketadan to‘ldiriladi
Создайте поля в шаблоне|Create fields in the template|Shablonda maydon yarating
Объекты|Objects|Obyektlar
Назад к документам|Back to documents|Hujjatlarga qaytish
Пакет документов|Document package|Hujjatlar to‘plami
Варианты ответа (с новой строки или через ;)|Answer options (one per line or separated by ;)|Javob variantlari (har biri yangi qatorda yoki ; bilan ajratilgan)
Для одного ответа выберите «Один вариант», для нескольких — «Несколько вариантов». Если указаны варианты для текстового поля, оно станет списком.|For one answer choose Single choice, for multiple answers choose Multiple choice. Text fields with options become lists.|Bitta javob uchun «Bitta variant», bir necha javob uchun «Bir necha variant»ni tanlang. Variantli matn maydoni ro‘yxatga aylanadi.
Можно выбрать несколько вариантов|Select multiple options|Bir nechta variantni tanlash mumkin
Введите название или ИНН|Enter name or tax ID|Nomi yoki STIRni kiriting
Открыть список поставщиков|Open supplier list|Yetkazib beruvchilar ro‘yxatini ochish
Поставщики не найдены|No suppliers found|Yetkazib beruvchilar topilmadi
Перевести на русский|Translate to Russian|Rus tiliga tarjima
Перевести на английский|Translate to English|Ingliz tiliga tarjima
Перевести на узбекский|Translate to Uzbek|O‘zbek tiliga tarjima
Перевод добавляется ниже оригинала|Translation is added below the original|Tarjima asl matn ostiga qo‘shiladi
Исходный текст уже на этом языке. Выберите другой язык.|The source text is already in this language. Choose another language.|Asl matn shu tilda. Boshqa tilni tanlang.
Перевод включён в документ выше.|Translation is included in the document above.|Tarjima yuqoridagi hujjatga kiritilgan.
Перевод устарел и не включается в итоговый документ.|The translation is outdated and is not included in the final document.|Tarjima eskirgan va yakuniy hujjatga kiritilmaydi.
`.trim();
const dictionary=new Map(rows.split('\n').map(line=>{let [key,en,uz]=line.split('|');return [key,{en,uz}]}));
const prefixes={'Рабочее пространство /':['Workspace /','Ish maydoni /'],'Версия ':['Version ','Versiya '],'Проверьте поля: ':['Check fields: ','Maydonlarni tekshiring: '],'Обязательных полей осталось: ':['Required fields remaining: ','Qolgan majburiy maydonlar: '],'Формула: ':['Formula: ','Formula: '],'Сохранено на сервере · v':['Saved to server · v','Serverda saqlandi · v'],'Передан в ':['Submitted to ','Yuborildi: '],'Перевод документа — ':['Document translation — ','Hujjat tarjimasi — '],'Добавлено полей: ':['Fields added: ','Maydonlar qo‘shildi: ']};
function tr(raw){if(language==='ru'||!raw)return raw;let text=raw.trim();if(!text)return raw;let lookup=dictionary.get(text)?.[language];if(!lookup){let i=language==='en'?0:1;for(let [pre,a] of Object.entries(prefixes))if(text.startsWith(pre)){lookup=a[i]+(pre==='Проверьте поля: '?text.slice(pre.length).split(', ').map(tr).join(', '):text.slice(pre.length));break}if(!lookup){let m=text.match(/^(\d+) полей · Версия (\d+) · (.*)$/);if(m)lookup=m[1]+(i===0?' fields · Version ':' maydon · Versiya ')+m[2]+' · '+tr(m[3]);else if((m=text.match(/^(.*) · Шаблон v(\d+)$/)))lookup=tr(m[1])+(i===0?' · Template v':' · Shablon v')+m[2];else if((m=text.match(/^За (\d+) дней$/)))lookup=i===0?'Last '+m[1]+' days':m[1]+' kun ichida'}}
if(!lookup&&text.includes(' · ')){let parts=text.split(' · '),mapped=parts.map(x=>dictionary.get(x)?.[language]||x);if(mapped.some((x,i)=>x!==parts[i]))lookup=mapped.join(' · ')}return lookup?raw.replace(text,lookup):raw}
const textCache=new WeakMap(),attrCache=new WeakMap();
function excluded(el){return el?.closest?.('[data-no-i18n],.rich-editor,.rich-page,.paper,.rich-content,.doc-stage,textarea,script,style,code,pre,svg,#sourceLanguage,#dokoLanguage')}
function translateNode(node){let el=node.parentElement;if(!el||excluded(el))return;let current=node.nodeValue,old=textCache.get(node),source=old&&old.output===current?old.source:current;if(el.tagName==='OPTION'&&!el.hasAttribute('value'))el.setAttribute('value',source.trim());let output=tr(source);textCache.set(node,{source,output});if(output!==current)node.nodeValue=output}
function scan(root){if(!root||root.nodeType!==1||excluded(root))return;let walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT),node;while(node=walker.nextNode())translateNode(node);for(let el of [root,...root.querySelectorAll('[title],[placeholder],[aria-label]')]){if(excluded(el))continue;let map=attrCache.get(el)||{};for(let attr of ['title','placeholder','aria-label']){if(!el.hasAttribute(attr))continue;let cur=el.getAttribute(attr),old=map[attr],source=old&&old.output===cur?old.source:cur,output=tr(source);map[attr]={source,output};if(output!==cur)el.setAttribute(attr,output)}attrCache.set(el,map)}}
function mount(){let top=document.querySelector('.top-actions');if(top&&!document.querySelector('#dokoLanguage')){let select=document.createElement('select');select.id='dokoLanguage';select.className='role-switch language-select';select.setAttribute('aria-label',language==='ru'?'Язык интерфейса':language==='uz'?'Interfeys tili':'Interface language');for(let[k,v]of Object.entries(LANGS)){let o=document.createElement('option');o.value=k;o.textContent=v;o.selected=k===language;select.append(o)}top.prepend(select)}document.documentElement.lang=language;document.title='Doko — '+tr('Документы');scan(document.querySelector('#app'));scan(document.querySelector('#modal'));scan(document.querySelector('#toast'))}
document.addEventListener('change',e=>{if(e.target.id==='dokoLanguage'){language=e.target.value;localStorage.setItem('doko-ui-language',language);render();mount()}});
let queued=false;const observer=new MutationObserver(()=>{if(!queued){queued=true;queueMicrotask(()=>{queued=false;mount()})}});observer.observe(document.body,{childList:true,subtree:true,characterData:true,attributes:true,attributeFilter:['title','placeholder','aria-label']});mount();
})();

