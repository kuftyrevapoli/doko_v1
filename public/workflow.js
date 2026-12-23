/* Local integration simulator. All IDs and outcomes are demo records, not external API responses. */
const DokoWorkflow=(()=>{
  const outcomes=['success','failed','unknown'];
  function requireOutcome(outcome){if(!outcomes.includes(outcome))throw Error('Некорректный результат операции')}
  function history(d,event){(d.transferHistory??=[]).unshift(event)}
  function transferKind(d){return d.transfer?.target|| (d.category==='Доверенность'?'BPM':'Oracle')}
  function canSubmit(d){return !d.deleted&&!d.approval&&!['success','unknown','completed'].includes(d.transfer?.state)}
  function accepted(d,attempt){d.transfer={...attempt,state:'success',externalId:attempt.externalId,returnInfo:d.transfer?.returnInfo||null,lastAttempt:{id:attempt.id,state:'success',date:attempt.date},pending:null}}
  function submit(d,details,outcome,context){
    requireOutcome(outcome);
    if(!canSubmit(d))throw Error('Передача недоступна в текущем статусе');
    const prior=d.transfer||{}, retry=prior.state==='returned';
    if(retry&&!prior.externalId)throw Error('Нет идентификатора возвращенного проекта');
    const target=transferKind(d),initiator=String(details.initiator||'').trim(),kind=String(details.kind||'').trim();
    if(!initiator||!kind||!details.versionId)throw Error('Заполните атрибуты и сохраните версию');
    const attempt={id:context.id,date:context.date,target,externalId:prior.externalId||target+'-'+context.id,
      versionId:details.versionId,snapshot:details.snapshot,initiator,kind,repeat:retry,
      ...(details.edition?.id===details.versionId?{edition:structuredClone(details.edition)}:{}),
      returnId:retry?prior.returnInfo?.id:null};
    const {edition,...historyAttempt}=attempt;
    history(d,{type:'submission',...historyAttempt,state:outcome,externalId:retry||outcome==='success'?attempt.externalId:null});
    if(outcome==='success')accepted(d,attempt);
    else if(outcome==='unknown')d.transfer={...prior,target,state:'unknown',date:context.date,externalId:retry?prior.externalId:null,pending:attempt,lastAttempt:{id:context.id,state:outcome,date:context.date}};
    else if(retry)d.transfer={...prior,state:'returned',lastAttempt:{id:context.id,state:outcome,date:context.date}};
    else d.transfer={target,state:'failed',externalId:null,date:context.date,lastAttempt:{id:context.id,state:outcome,date:context.date}};
    return d.transfer;
  }
  // Incoming event is correlated by the target system AND external project ID.
  function receiveReturn(drafts,event){
    const matches=drafts.filter(d=>!d.deleted&&d.transfer?.target===event.target&&d.transfer?.externalId===event.externalId&&event.externalId);
    if(matches.length!==1)throw Error('Проект не найден или неоднозначен');
    const d=matches[0];
    if(d.transferHistory?.some(x=>x.type==='return'&&x.id===event.id))return {draft:d,duplicate:true};
    if(d.transfer.state!=='success')throw Error('Возврат возможен только после успешной передачи');
    const remarks=String(event.remarks||'').trim(), reviewer=String(event.reviewer||'').trim();
    if(!remarks||!reviewer)throw Error('Укажите замечания и согласующего');
    const info={id:event.id,date:event.date,remarks,reviewer,target:event.target,externalId:event.externalId,versionId:d.transfer.versionId||null};
    history(d,{type:'return',...info});
    d.transfer={...d.transfer,state:'returned',returnInfo:info,lastAttempt:null};
    return {draft:d,duplicate:false};
  }
  // Explicit simulated reconciliation; never blindly resend an unknown outcome.
  function reconcile(d,exists,date){
    const t=d.transfer,p=t?.pending;
    if(t?.state!=='unknown'||!p)throw Error('Нет операции для сверки');
    history(d,{type:'reconciliation',id:p.id,date,target:p.target,externalId:exists?p.externalId:t.externalId||null,state:exists?'success':'failed',versionId:p.versionId,repeat:p.repeat});
    if(exists)accepted(d,p);
    else if(p.repeat)d.transfer={...t,state:'returned',pending:null,lastAttempt:{id:p.id,state:'failed',date}};
    else d.transfer={target:p.target,state:'failed',externalId:null,date,lastAttempt:{id:p.id,state:'failed',date}};
    return d.transfer;
  }
  function beginPrint(d,details){
    if(d.deleted||!details.id||!details.versionId)throw Error('Не удалось зафиксировать версию для печати');
    const events=d.printEvents??=[];
    const old=events.find(e=>e.id===details.id);if(old)return old;
    const event={id:details.id,draftId:d.id,title:details.title,versionId:details.versionId,documentIndex:details.documentIndex,
      externalId:d.transfer?.target==='Oracle'?d.transfer.externalId||null:null,
      target:'Oracle',requestedAt:details.date,actor:details.actor,actorId:details.actorId||null,
      state:'pending_confirmation',markState:'not_sent',attempts:[]};
    events.unshift(event);return event;
  }
  function findPrint(d,id){const e=d.printEvents?.find(x=>x.id===id);if(!e)throw Error('Операция печати не найдена');return e}
  function confirmPrint(d,id,printed,date){
    const e=findPrint(d,id);
    if(e.state!=='pending_confirmation')throw Error('Операция печати уже обработана');
    e.state=printed?'printed':'cancelled';e.confirmedAt=date;return e;
  }
  function sendPrintMark(d,id,outcome,date){
    requireOutcome(outcome);
    const e=findPrint(d,id);
    if(e.state!=='printed')throw Error('Печать не подтверждена');
    if(e.markState==='success')return e; // same event ID, no duplicate mark
    if(e.markState==='unknown')throw Error('Требуется сверка отметки в Oracle');
    e.attempts.push({date,state:outcome});e.markState=outcome;
    if(outcome==='success')e.markedAt=date;
    return e;
  }
  function reconcilePrint(d,id,exists,date){
    const e=findPrint(d,id);
    if(e.markState!=='unknown')throw Error('Нет неопределенной отметки для сверки');
    e.attempts.push({date,state:exists?'success':'failed',reconciliation:true});
    e.markState=exists?'success':'failed';if(exists)e.markedAt=date;
    return e;
  }
  return {canSubmit,transferKind,submit,receiveReturn,reconcile,beginPrint,findPrint,confirmPrint,sendPrintMark,reconcilePrint};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=DokoWorkflow;
