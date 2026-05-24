from app import app

with app.test_client() as client:
    results = []
    for rule in sorted(app.url_map.iter_rules(), key=lambda r: r.rule):
        if rule.endpoint == 'static':
            continue
        methods = sorted(rule.methods - {'HEAD', 'OPTIONS'})
        for method in methods:
            if method == 'GET':
                resp = client.get(rule.rule)
            elif method == 'POST':
                resp = client.post(rule.rule, data={})
            else:
                resp = client.open(rule.rule, method=method)
            results.append((rule.rule, method, resp.status_code, resp.location if resp.status_code in (301, 302) else ''))

with open('route_health_check_results.txt', 'w', encoding='utf-8') as f:
    for url, method, status, location in results:
        f.write(f'{url} {method} => {status} {location}\n')
