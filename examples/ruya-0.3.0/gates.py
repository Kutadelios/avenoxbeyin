"""Pure functions extracted from the 0.3.0 trial, engine and queue modules."""
import hashlib
import html
import json
import re

def dumps(o):return json.dumps(o,ensure_ascii=False,separators=(',',':'),allow_nan=False)

def key(x):
    return hashlib.sha256(dumps(x).encode()).hexdigest()
def independent(refs,ids):
    unique=set();texts=set();spans={}
    for i in ids:
        r=refs[i]
        if r.get('derived'):continue
        text=' '.join(r['text'].casefold().split())
        if text in texts:continue
        event=r.get('event') or (r['doc_id'],r['start'],r['end'])
        if event in unique:continue
        ranges=spans.setdefault(r['doc_id'],[])
        if any(max(low,r['start'])<=min(high,r['end']) for low,high in ranges):continue
        ranges.append((r['start'],r['end']))
        texts.add(text);unique.add(event)
    return len(unique)

def eligible(result,refs,prior=()):
    ready=[];seen=set(prior);review=[]
    for cand in result['candidates']:
        card=cand.get('card');reason=None
        if cand['status']!='accepted' or not card:continue
        card=dict(card)
        target=card['target_id']
        ids=list(dict.fromkeys([*card['source_ids'],*cand['success_ids'],*card['counter_ids']]))
        if target not in refs:
            choices=[i for i in ids if i in refs and refs[i]['doc_id']==target]
            if len(choices)==1:target=choices[0]
        if not cand['reviews'] or cand['reviews'][-1]['verdict']!='approve':
            reason='needs_fresh_approval'
        elif not target or not set(ids+[target])<=refs.keys():reason='incomplete_reference'
        elif independent(refs,[*card['source_ids'],target])<2:reason='duplicate_or_derived'
        elif card['kind']=='skill' and independent(refs,cand['success_ids'])<2:reason='no_two_independent_successes'
        elif re.search(r'(?i)https?://|[a-z]:[\\/]|@|<[^>]+>|(?:api[_ -]?key|password)\s*=|[\x00-\x08]',dumps(card)):
            reason='unsafe_output'
        if not reason:
            card['target_id']=target
            card['source_ids']=[i for i in dict.fromkeys(card['source_ids']+cand['success_ids']) if i!=target and i not in card['counter_ids']]
            if not card['source_ids']:reason='no_support'
            def fact(i):
                x=refs[i]
                return x.get('event') or key(' '.join(x['text'].casefold().split()))
            fp=key([card['kind'],fact(target),sorted(set(map(fact,ids+[target])))])
            if fp in seen:reason='duplicate'
        if not reason:
            seen.add(fp)
            ready.append((fp,card))
        review.append(dict(id=cand['candidate_id'],status=reason or 'ready',evidence_sufficient=cand['sufficiency']['sufficient_for_card'],requires_user_decision=True))
    return ready,review

def render(text):
    return re.sub(r'([\\\[\]*_#`|!])',r'\\\1',html.escape(text,quote=False))

def method(item,k,links):
    skill=item['skill']
    return '\n'.join(['---','name: ruya-'+k,'description: '+json.dumps(skill['when'],ensure_ascii=False),
        'status: draft','activation: manual','---','','# '+render(item['target']),'',
        'Pasif inceleme taslağı. Kaynakları ve istisnayı yeniden kontrol et.','',
        *(['## Kapsam',render(item['scope']),''] if item.get('scope') else []),'## Kullanım koşulu',render(skill['when']),'','## Gözlenen yarar',render(item['reason']),'',
        '## Adımlar',*['- '+render(t) for t in skill['steps']],'','## İstisna',render(skill['exception']),
        '','## Sonraki sınama',render(skill['test']),'','## Kanıt',*links,''])
