"""Read-only access to the skill's attributed source snapshot; Python 3 stdlib."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path

REFS = Path(__file__).resolve().parents[1] / 'references'


def read_json(name):
    return json.loads((REFS / name).read_text(encoding='utf-8'))


def lines(name):
    return [json.loads(x) for x in (REFS / name).read_text(encoding='utf-8').splitlines() if x.strip()]


def emit(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


def terms(query):
    return [x.casefold() for x in re.findall(r'\w+', query, re.UNICODE)]


def relevance(text, query):
    text = text.casefold()
    words = terms(query)
    if not words:
        return 0
    hits = [text.count(word) for word in words]
    score = sum((1 + math.log1p(n)) * min(len(word), 8) for word, n in zip(words, hits) if n)
    if all(hits):
        score *= 2
    if not score:
        for word in words:
            if len(word) > 2 and re.fullmatch(r'[\u4e00-\u9fff]+', word):
                score += 0.15 * sum(1 for i in range(len(word) - 1) if word[i:i+2] in text)
    return score


def snippet(text, query, window):
    offsets = [text.casefold().find(x) for x in terms(query) if x in text.casefold()]
    start = max(0, (min(offsets) if offsets else 0) - window // 3)
    end = min(len(text), start + window)
    return {'excerpt_start':start, 'excerpt_end':end, 'excerpt':text[start:end],
            'truncated':start > 0 or end < len(text)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('search')
    p.add_argument('--query', required=True)
    p.add_argument('--kind', choices=['book','interview','supplement','all'], default='book')
    p.add_argument('--limit', type=int, default=4)
    p.add_argument('--window', type=int, default=850)
    p = sub.add_parser('page')
    p.add_argument('number', type=int)
    p.add_argument('--radius', type=int, default=0, choices=[0,1,2])
    p = sub.add_parser('section')
    p.add_argument('section_id')
    p = sub.add_parser('index')
    p.add_argument('--query', default='')
    p.add_argument('--limit', type=int, default=8)
    p = sub.add_parser('qa')
    p.add_argument('qa_id')
    p = sub.add_parser('source')
    p.add_argument('source_id')
    sub.add_parser('audit')
    args = parser.parse_args()
    if hasattr(args,'limit') and not 1 <= args.limit <= 30:
        parser.error('limit must be between 1 and 30')
    if hasattr(args,'window') and not 200 <= args.window <= 5000:
        parser.error('window must be between 200 and 5000')
    pages = lines('book-pages.jsonl')
    index = read_json('book-index.json')['sections']
    supplement = read_json('self-sources.json')
    if args.command == 'page':
        if not any(x['pdf_page'] == args.number for x in pages):
            raise SystemExit('No exported text for this PDF page; body pages are 7-96.')
        emit([x for x in pages if abs(x['pdf_page'] - args.number) <= args.radius])
    elif args.command == 'section':
        match = next((x for x in index if x['section'] == args.section_id), None)
        if not match:
            raise SystemExit('Unknown section; use index search.')
        emit({'section_analysis':match, 'pages':[x for x in pages if x['pdf_page'] in match['pdf_pages']],
              'limit':'Analysis is not verbatim; full pages may include neighboring sections.'})
    elif args.command == 'index':
        ranked = [(relevance(' '.join(str(x.get(k,'')) for k in ['section','title','claim','reasoning']), args.query),x) for x in index]
        if args.query:
            ranked.sort(key=lambda x:(-x[0],x[1]['section']))
        emit({'query':args.query, 'results':[x for score,x in ranked if score > 0 or not args.query][:args.limit],
              'limit':'Keyword ranking is routing, not proof of semantic support or corpus completeness.'})
    elif args.command == 'qa':
        match = next((x for x in lines('interviews.jsonl') if x['id'] == args.qa_id), None)
        if match is None:
            raise SystemExit('Unknown interview QA id.')
        related = []
        all_qa = {x['id']:x for x in lines('interviews.jsonl')}
        for edge in supplement['relations']:
            other = edge['parent_qa_id'] if edge['id'] == args.qa_id else edge['id'] if edge['parent_qa_id'] == args.qa_id else None
            if other:
                related.append({'direction':'parent' if edge['id']==args.qa_id else 'child',
                    'relation':edge['relation'],'adjacent_in_source':edge['adjacent_in_source'],
                    'context_note':edge['context_note'],'qa':all_qa[other]})
        emit({**match,'related_qa':related})
    elif args.command == 'source':
        match = next((x for x in supplement['sources'] if x['id']==args.source_id),None)
        if match is None:
            raise SystemExit('Unknown supplemental source id.')
        emit({'source':match,
            'qa':[x for x in lines('interviews.jsonl') if x['source_id']==args.source_id],
            'article_claims':[x for x in supplement['article_claims'] if x['source_id']==args.source_id],
            'relations':[x for x in supplement['relations'] if x['source_id']==args.source_id],
            'analyst_notes':[x for x in supplement['analyst_notes'] if args.source_id in x['sources']],
            'limit':supplement['review_limit']})
    elif args.command == 'search':
        if not terms(args.query):
            parser.error('query must contain a word or Chinese text')
        results = []
        if args.kind in ['book','all']:
            for x in pages:
                score = relevance(x['text'],args.query)
                if score:
                    results.append({'kind':'book','id':x['id'],'pdf_page':x['pdf_page'],
                                    'printed_page':x['printed_page'],'text_sha256':x['text_sha256'],
                                    'score':round(score,3),
                                    'match_type':'term' if any(word in x['text'].casefold() for word in terms(args.query)) else 'fragment',
                                    **snippet(x['text'],args.query,args.window)})
        if args.kind in ['interview','all']:
            for x in lines('interviews.jsonl'):
                text = x['question_summary']+'\n'+x['answer_summary']+'\n'+x['context']
                score = relevance(text,args.query)
                if score:
                    results.append({'kind':'interview_semantic_summary','id':x['id'],
                                    'source_url':x['source']['url'],'published_date':x['source']['published_date'],
                                    'question_time':x.get('question_time'),'not_verbatim':True,'score':round(score,3),
                                    'match_type':'term' if any(word in text.casefold() for word in terms(args.query)) else 'fragment',
                                    **snippet(text,args.query,args.window)})
        if args.kind in ['supplement','all']:
            source_map={x['id']:x for x in supplement['sources']}
            for x in supplement['article_claims']:
                text=x['topic']+'\n'+x['summary']
                score=relevance(text,args.query)
                if score:
                    source=source_map[x['source_id']]
                    results.append({'kind':'article_or_report_semantic_summary','id':x['id'],
                        'source_id':x['source_id'],'source_url':source['url'],'published_date':source['published_date'],
                        'not_verbatim':True,'is_real_interview_qa':False,'locator':x['locator'],'score':round(score,3),
                        'match_type':'term' if any(word in text.casefold() for word in terms(args.query)) else 'fragment',
                        **snippet(text,args.query,args.window)})
            for source in supplement['sources']:
                x=source['expression_fragment'];text=x['text']
                score=relevance(text,args.query)
                if score:
                    results.append({'kind':'published_text_short_fragment','id':'FRAGMENT_'+source['id'],
                        'source_id':source['id'],'source_url':source['url'],'published_date':source['published_date'],
                        'not_verbatim':False,'audio_verified':False,'locator':x['locator'],
                        'text_sha256':x['text_sha256'],'score':round(score,3),
                        'match_type':'term' if any(word in text.casefold() for word in terms(args.query)) else 'fragment',
                        **snippet(text,args.query,args.window)})
        if any(x['match_type']=='term' for x in results):
            results=[x for x in results if x['match_type']=='term']
        order={'book':0,'interview_semantic_summary':1,'article_or_report_semantic_summary':2,'published_text_short_fragment':3}
        results.sort(key=lambda x:(order[x['kind']],-x['score'],x['id']))
        emit({'query':args.query,'results':results[:args.limit],
              'limit':'Hits are leads: read full context. No hit does not mean he never said it.'})
    elif args.command == 'audit':
        failures = [x['id'] for x in pages if hashlib.sha256(x['text'].encode('utf-8')).hexdigest()!=x['text_sha256']]
        ids = [x['id'] for x in pages]
        qa = lines('interviews.jsonl')
        if len(ids)!=len(set(ids)) or sorted(x['pdf_page'] for x in pages)!=list(range(7,97)):
            failures.append('page_coverage')
        if any(x['question_origin']!='paraphrase' or x['answer_origin']!='paraphrase' for x in qa):
            failures.append('unreviewed_origin_format')
        qa_map={x['id']:x for x in qa}
        source_ids=[x['id'] for x in supplement['sources']]
        if len(qa_map)!=len(qa) or len(source_ids)!=len(set(source_ids)):
            failures.append('duplicate_qa_or_source_id')
        for x in supplement['article_claims']:
            if x['source_id'] not in source_ids or x['is_real_interview_qa'] or x['origin']!='paraphrase':
                failures.append('article_attribution:'+x['id'])
        for source in supplement['sources']:
            x=source['expression_fragment']
            if x['audio_verified'] or x['origin']!='short_exact_excerpt_of_published_text' or hashlib.sha256(x['text'].encode('utf-8')).hexdigest()!=x['text_sha256']:
                failures.append('fragment_provenance:'+source['id'])
        for edge in supplement['relations']:
            if edge['id'] not in qa_map or edge['parent_qa_id'] not in qa_map or qa_map[edge['id']]['source_id']!=qa_map[edge['parent_qa_id']]['source_id']:
                failures.append('relation_endpoint:'+edge['id'])
        emit({'ok':not failures,'book_pages':len(pages),'sections':len(index),
              'interview_semantic_summaries':len(qa),'supplemental_source_works':len(source_ids),
              'article_claims':len(supplement['article_claims']),'published_short_fragments':len(source_ids),
              'supplemental_relation_edges':len(supplement['relations']),'failures':failures,
              'limit':'Hash/origin checks do not verify OCR, historical facts, or semantic fidelity.'})
        if failures:
            raise SystemExit(1)


if __name__=='__main__':
    main()
