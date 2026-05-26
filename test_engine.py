import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from signal_engine import SignalEngine

e = SignalEngine('blaze_double.db')
sig = e.get_signal()
print('=== SINAL OK ===')
print('  Cor:', sig.color_name)
print('  Conf:', f'{sig.confidence*100:.1f}%')
print('  Tipo:', sig.entry_type)
print('  Estrategias disparando:', len(sig.strategies_firing))
print('  White Hazard:', f'{sig.white_hazard*100:.0f}%')
print('  Gap Branca:', sig.dist_last_white, 'rodadas')
print('  Regime:', sig.regime)
print()
print('Top 5 estrategias:')
for s in sig.strategies_firing[:5]:
    print(f"  - {s['name']} ({s['acc']}%)")

print()
strats = e.get_top_strategies(3)
print('Top 3 catalogo:', [s['name'] for s in strats])

stats = e.get_stats()
print('Total giros:', stats['total_rounds'])
print('Winrate geral:', stats['pred_winrate'], '%')
print()
print('Dicionario sinal:')
d = sig.to_dict()
for k, v in d.items():
    if k not in ('strategies_firing', 'vote_breakdown'):
        print(f"  {k}: {v}")
