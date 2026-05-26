import re
code = open('data_fetcher.py', encoding='utf8').read()
code = code.replace("sub_msg = '42[\"cmd\", {\"id\":\"subscribe\", \"payload\":{\"room\":\"double_v2\"}}]'", "sub_msg = '423[\"cmd\", {\"id\":\"subscribe\", \"payload\":{\"room\":\"double_v2\"}}]'")
code = code.replace("time.sleep(20)", "time.sleep(5)")
code = code.replace("raw[2:]", "raw.split('[', 1)[1]")
code = code.replace("if len(payload_str) == 2:", "")
code = code.replace("payload_str = \"[\" + payload_str[1]", "")
open('data_fetcher.py', 'w', encoding='utf8').write(code)
