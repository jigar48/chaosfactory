"""First-pass text screen. It errs towards sending things to a person; it is not a substitute for review."""
import re, unicodedata
RULES = [('violence', r'\b(kill(s|ing)?|murder|suicid\w*|self.?harm|behead\w*|shoot(ing)? (people|kids|him|her)|terroris\w+|bomb(ing)?s?|massacre)\b'), ('sexual', r'\b(porn\w*|nude\w*|naked|sex(y|ual)?|erotic\w*|nsfw|fetish)\b'), ('hate', r'\b(nazis?|racial slur|ethnic cleansing|white power|genocid\w+)\b'), ('dangerous imitation', r'\b(tide pod|choking game|drink bleach|play with (a )?(gun|knife)|jump off (a )?roof)\b'), ('real person', r'\b(trump|biden|modi|putin|elon musk|taylor swift|shah ?rukh|ambani)\b'), ('existing character', r'\b(mickey|minion(s)?|pikachu|pok[eé]mon|spider.?man|batman|elsa|peppa|sponge ?bob|doraemon|chhota bheem|homer simpson|shrek|bluey)\b'), ('link', r'https?://|www\.')]
def screen(*texts):
    t = unicodedata.normalize('NFKC', ' '.join(x or '' for x in texts)).lower(); return [n for n, p in RULES if re.search(p, t)]
