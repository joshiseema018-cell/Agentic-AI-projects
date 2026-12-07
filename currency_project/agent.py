import os, json, requests
from pathlib import Path
from dotenv import load_dotenv
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
LLM_API_URL=os.getenv("LLM_API_URL")
LLM_API_KEY=os.getenv("LLM_API_KEY")
LLM_MODEL=os.getenv("LLM_MODEL")
EXCHANGE_API_URL="https://api.frankfurter.dev/v1"
class AgentError(Exception): pass

def extract_json(data):
    try:
        content=data["choices"][0]["message"]["content"]
        if isinstance(content,list):
            content=''.join(x.get('text','') for x in content if isinstance(x,dict))
        return json.loads(content.strip())
    except Exception:
        raise AgentError('Unable to understand the response received from the LLM.')

def understand_request(user_input):

    if not LLM_API_URL or not LLM_API_KEY or not LLM_MODEL:
        raise AgentError(
            'LLM configuration is missing. Please check your .env file.'
        )

    system_prompt = """
    You are a currency conversion assistant.

    Extract the following information from the user's request:
    1. amount
    2. from_currency
    3. to_currency

    Rules:
    - Identify currencies using their three-letter ISO codes.
    - INR means Indian Rupee.
    - USD means US Dollar.
    - EUR means Euro.
    - If the user says "convert 100 USD to INR",
      return amount=100, from_currency=USD, to_currency=INR.
    - If the user provides only one currency, do not guess
      the missing currency.
    - If information is missing, return null for that field.

    Return only valid JSON in this format:

    {
        "amount": 100,
        "from_currency": "USD",
        "to_currency": "INR"
    }
    """

    payload = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input}
        ],
        "temperature": 0
    }

    headers = {
        "Authorization": f"Bearer {LLM_API_KEY}",
        "Content-Type": "application/json"
    }

    try:
        r = requests.post(
            LLM_API_URL,
            headers=headers,
            json=payload,
            timeout=45
        )

        r.raise_for_status()

        parsed = extract_json(r.json())

        # Validate the LLM response
        if not isinstance(parsed, dict):
            raise AgentError("Invalid response from the LLM.")

        amount = parsed.get("amount")
        from_currency = parsed.get("from_currency")
        to_currency = parsed.get("to_currency")

        if amount is None or from_currency is None or to_currency is None:
            raise AgentError(
                "Please provide both currencies. "
                "Example: Convert 100 USD to INR."
            )

        return {
            "amount": float(amount),
            "from_currency": from_currency.strip().upper(),
            "to_currency": to_currency.strip().upper()
        }

    except requests.exceptions.Timeout:
        raise AgentError("The LLM API request timed out.")

    except AgentError:
        raise

    except Exception as e:
        raise AgentError(str(e))

def get_currencies():
    r=requests.get(f"{EXCHANGE_API_URL}/currencies",timeout=20)
    r.raise_for_status(); return r.json()

def get_exchange_rate(frm,to):
    r=requests.get(f"{EXCHANGE_API_URL}/latest",params={"base":frm,"symbols":to},timeout=20)
    r.raise_for_status(); d=r.json(); return float(d['rates'][to]), d.get('date','')

def convert(user_input):
    details=understand_request(user_input)
    amount=details['amount']; frm=details['from_currency']; to=details['to_currency']
    currencies=get_currencies()
    if frm not in currencies: raise AgentError(f'{frm} is not a supported currency.')
    if to not in currencies: raise AgentError(f'{to} is not a supported currency.')
    rate,date=(1.0,'No conversion required') if frm==to else get_exchange_rate(frm,to)
    return {"original_amount":amount,"source_currency":frm,"source_name":currencies[frm],"converted_amount":amount*rate,"target_currency":to,"target_name":currencies[to],"exchange_rate":rate,"rate_date":date}
