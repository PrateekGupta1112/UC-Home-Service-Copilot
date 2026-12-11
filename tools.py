"""Executable, read-only tools. No UC API or scraping."""
import json
from pathlib import Path
from decimal import Decimal, InvalidOperation

KB = json.loads(Path(__file__).with_name('knowledge_base.json').read_text())

def lookup_service(category):
    return KB.get(category)

def analyze_problem(plan):
    return {'summary': plan['summary'], 'category': plan['category'],
            'context': plan['context'], 'missing': plan['missing']}

def check_service_need(plan):
    # An estimate or a category alone is not evidence of genuine need.
    if plan['need'] == 'present' and plan['evidence'].strip():
        return 'present'
    if plan['need'] == 'not_indicated' and plan['evidence'].strip():
        return 'not_indicated'
    return 'unclear'

def request_clarification(category, missing=""):
    if missing.strip() and missing.strip().endswith("?"):
        # The model supplies a customer-facing question, not a generic KB checklist.
        return missing.strip()
    questions = {'plumbing':'Where is the problem, and what have you actually noticed?',
                 'electrical':'What work is required, or what symptoms have you noticed? Do not inspect live wiring.',
                 'ac':'Is there a current fault, or are you checking whether manufacturer-recommended maintenance is due?'}
    return questions.get(category, 'Which household item or system is affected, and what have you noticed?')

def money(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        n = Decimal(str(value))
        if not n.is_finite() or n < 0 or n > 10_000_000 or n != n.quantize(Decimal('.01')):
            return None
        return n.quantize(Decimal('.01'))
    except (InvalidOperation, ValueError):
        return None

def check_quote(plan):
    rows = []
    for item in plan['items']:
        amount = money(item['amount'])
        rows.append({'Line item':item['label'], 'Amount (INR)':str(amount) if amount is not None else 'Not clear'})
    vals = [money(x['amount']) for x in plan['items']]
    total = money(plan['total'])
    subtotal = sum(vals, Decimal('0.00')) if vals and all(x is not None for x in vals) else None
    if subtotal is None or total is None or not plan['itemization_complete']:
        status = 'Cannot reconcile the full total: itemisation, adjustments or stated total are incomplete.'
    elif subtotal == total:
        status = 'Extracted line-item sum matches the extracted stated total.'
    else:
        status = 'Extracted line-item sum differs from the stated total. Verify taxes, discounts, omissions and transcription before drawing conclusions.'
    discrepancy = str(abs(total-subtotal)) if subtotal is not None and total is not None and total!=subtotal else None
    direction = ('higher' if total>subtotal else 'lower') if discrepancy is not None else None
    return {'difference':discrepancy,'direction':direction,'rows':rows, 'sum':str(subtotal) if subtotal is not None else None,
            'total':str(total) if total is not None else None, 'status':status,
            'fairness':'Not assessed: no verified comparable local market benchmark is available.',
            'questions':(['What explains the ₹'+discrepancy+' difference between the stated total and listed charges?'] if discrepancy else []) + ['What exact work and parts are included?', 'Are labour, taxes and visit fees included in the total?', 'Why is any proposed replacement necessary, and what warranty applies?']}


def assess_service_confidence(plan, specialised=False):
    """Decision support only: never certify UC scope, prices or provider expertise."""
    concern=plan.get('provider_concern') or 'You want to know whether a provider is suitable for this particular job.'
    if specialised:
        return {'concern':concern, 'guidance':'Complete or extensive house rewiring needs a qualified electrician with experience in that scope. A provider familiar with your home may have useful context; verify qualifications and the proposed work regardless of provider.', 'checks':['Experience with full-house rewiring and an on-site assessment of your existing setup.', 'A written scope, materials, safety testing, and applicable qualifications.', 'A clear estimate, responsibility for the work and any warranty terms.'], 'uc_note':'I cannot verify that UC offers complete rewiring for your home or that a particular professional is qualified for it. Confirm the exact scope and expertise independently before deciding.', 'allow_uc_link':False}
    return {'concern':concern, 'guidance':'It makes sense to compare providers on the requirements that matter for this specific job. Ask for evidence rather than relying only on familiarity or platform trust.', 'checks':['Confirm experience with this exact work and the required qualifications.', 'Ask what is included, how the cause will be confirmed, and what could change the estimate.', 'Check timing, written charges and any applicable warranty or accountability.'], 'uc_note':'I cannot verify UC’s current service scope, individual expertise, availability or charges. If you want to consider UC, check those details on the official platform before deciding.', 'allow_uc_link':plan.get('category') in ('plumbing','electrical','ac')}
