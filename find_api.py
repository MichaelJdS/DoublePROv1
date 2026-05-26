import urllib.request, re
req = urllib.request.Request('https://blaze.bet.br/pt/games/double', headers={'User-Agent': 'Mozilla/5.0'})
html = urllib.request.urlopen(req).read().decode('utf-8')
js_files = [m for m in re.findall(r'src=.([^>]+)\.js', html)]
for js in js_files:
    url = js if js.startswith('http') else 'https://blaze.bet.br' + js + '.js'
    try:
        r = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        content = urllib.request.urlopen(r).read().decode('utf-8', errors='ignore')
        if 'roulette' in content or 'double' in content:
            print('FOUND IN', url)
            matches = re.findall(r'/api/[a-zA-Z0-9_/-]+', content)
            if matches:
                print(list(set(matches)))
    except:
        pass
