# Code examples — cURL / Node.js / PHP

Python lives in `scripts/crm_api.py` (`CrmApiClient`). Below are the same calls in cURL, Node.js
and PHP. In every language: send `Authorization: Bearer <apiKey>` and, on writes,
`Content-Type: application/json` with a **raw JSON** body (a non-JSON content-type is the #1 cause
of a spurious `415`→`500`). Default base URL = sandbox `https://crm-api-demo.match-trader.com`.

## cURL

```bash
BASE="https://crm-api-demo.match-trader.com"
KEY="YOUR_API_KEY"

# Smoke test / list offers (no params required)
curl -s "$BASE/v1/offers" -H "Authorization: Bearer $KEY" -H "Accept: application/json"

# Create account (+ trading account, because offerUuid is present)
curl -s -X POST "$BASE/v1/accounts" \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
  --data-raw '{"email":"jane@example.com","password":"abcd1234",
    "offerUuid":"<offerUuid>","personalDetails":{"firstname":"Jane","lastname":"Doe"}}'

# Manual deposit
curl -s -X POST "$BASE/v1/deposits/manual" \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
  --data-raw '{"systemUuid":"<systemUuid>","login":"<login>",
    "paymentGatewayUuid":"<gatewayUuid>","amount":150,"comment":"test deposit"}'

# Open a position
curl -s -X POST "$BASE/v1/trading-accounts/positions/open" \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
  --data-raw '{"systemUuid":"<systemUuid>","login":"<login>",
    "instrument":"EURUSD","orderSide":"BUY","volume":0.10}'

# One-Time-Token (needs the OTT right + whitelisted IP)
curl -s -X POST "$BASE/v1/one-time-token" \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
  --data-raw '{"email":"jane@example.com","validityTime":30}'
```

## Node.js (built-in fetch, Node 18+)

```js
const BASE = "https://crm-api-demo.match-trader.com";
const KEY  = process.env.CRM_API_TOKEN;

async function call(method, path, body) {
  const res = await fetch(`${BASE}/${path}`, {
    method,
    headers: {
      "Authorization": `Bearer ${KEY}`,
      "Accept": "application/json",
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const text = await res.text();
  if (!res.ok) {
    // HTML body => infra/WAF/IP (not your payload); JSON body => application error
    const isHtml = text.trimStart().startsWith("<");
    throw new Error(`HTTP ${res.status} [${isHtml ? "infrastructure" : "application"}]: ${text.slice(0, 300)}`);
  }
  return res.status === 204 || !text ? null : JSON.parse(text);
}

// examples
const offers = await call("GET", "v1/offers");
await call("POST", "v1/deposits/manual", {
  systemUuid: "<systemUuid>", login: "<login>",
  paymentGatewayUuid: "<gatewayUuid>", amount: 150, comment: "test deposit",
});
```

## PHP (cURL)

```php
<?php
$BASE = "https://crm-api-demo.match-trader.com";
$KEY  = getenv("CRM_API_TOKEN");

function crm_call($method, $path, $body = null) {
    global $BASE, $KEY;
    $ch = curl_init("$BASE/$path");
    $headers = ["Authorization: Bearer $KEY", "Accept: application/json"];
    curl_setopt($ch, CURLOPT_CUSTOMREQUEST, $method);
    curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
    if ($body !== null) {
        $headers[] = "Content-Type: application/json";
        curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode($body));
    }
    curl_setopt($ch, CURLOPT_HTTPHEADER, $headers);
    $resp = curl_exec($ch);
    $code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    curl_close($ch);
    if ($code < 200 || $code >= 300) {
        $kind = (strlen($resp) && $resp[0] === '<') ? "infrastructure" : "application";
        throw new Exception("HTTP $code [$kind]: " . substr($resp, 0, 300));
    }
    return ($code === 204 || $resp === "") ? null : json_decode($resp, true);
}

$offers = crm_call("GET", "v1/offers");
crm_call("POST", "v1/deposits/manual", [
    "systemUuid" => "<systemUuid>", "login" => "<login>",
    "paymentGatewayUuid" => "<gatewayUuid>", "amount" => 150, "comment" => "test deposit",
]);
```

> All three mirror `scripts/crm_api.py`: Bearer auth, JSON content-type on writes, treat `204` as
> success, and distinguish HTML (infra) from JSON (application) error bodies.
