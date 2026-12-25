def form(s,case):
    """Словарь ограничен склоняемыми именами и профессиями пакета.
    n — именительный, g — родительный, d — дательный, a — винительный,
    i — творительный. Все лица одушевлённые."""
    if case=='n':
        return s
    s={'Павел':'Павл','Пётр':'Петр'}.get(s,s)
    if s.endswith('ая'):
        return s[:-2]+('ую' if case=='a' else 'ей' if s.endswith('чая') else 'ой')
    if s.endswith('а'):
        e='и' if s[-2] in 'жчшщгкх' else 'ы'
        return s[:-1]+dict(g=e,d='е',a='у',i='ой')[case]
    if s.endswith('я'):
        return s[:-1]+dict(g='и',d='и' if s.endswith('ия') else 'е',a='ю',i='ей')[case]
    if s.endswith('ец'):
        return s[:-2]+'ц'+dict(g='а',a='а',d='у',i='ом')[case]
    if s.endswith(('ь','й')):
        return s[:-1]+dict(g='я',a='я',d='ю',i='ем')[case]
    return s+dict(g='а',a='а',d='у',i='ом')[case]


