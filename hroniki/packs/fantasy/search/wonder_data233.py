"""Properties offered by the fantasy pack and the semantics of individual actions.
No sequences, endings, characters or scoring exceptions live here.
"""
# Origin -> public family, properties made available by this fact.
POWERS={
 'bind_body':('поднятие из могилы','afterlife binding memory'),
 'dead_rise':('войско мёртвых','binding memory'),
 'soul_return':('дух-хранитель','afterlife memory'),
 'soul_taken':('похищение души','captivity'),
 'form_change':('превращение','other_body'),
 'organ_graft':('пересадка','foreign_tissue'),
 'organ_brew':('чудесное лекарство','medicine'),
 'pact':('сделка с дьяволом','pledged debt_magic'),
 'hex':('проклятие','compulsion'),
 'drink':('любовное зелье','enchantment'),
 'law_bell':('украденная слава','mute'),
 'law_weight':('нарушенное слово','weight'),
 'law_heat':('сохранённый жар','stored_heat'),
 'law_strike':('закон о плате мёртвым','dead_claim'),
 'relic_awake':('живая реликвия','own_will'),
 'legend_origin':('сила песни','living_song'),
 'gate_open':('врата','passage'),
 'egg_hatch':('дракон из яйца','winged_ally'),
 'feather':('жар-птица','living_fire'),
 'peril':('чудовище','monster'),
 'summon':('призыв','summons'),
 'grove':('священная роща','grove'),
 'wish_crown':('заколдованная корона','wish'),
 'cursed_land':('проклятая земля','blight'),
 'awaken':('пробуждение','monster'),
}
# Requirements are facts about the operation itself. E.g. a blow, a new
# crown, a death and a transfer of gold never prove an enchantment.
NEEDS={
 'bind_struggle':'binding','leave_legion':'binding','forced_service':'binding',
 'defy_order':'binding','stay_blade':'memory','keep_bound':'binding','ask_rest':'binding',
 'unbound':'binding','law_strike':'binding','law_wage':'dead_claim','law_confess':'mute','law_repay':'weight',
 'law_furnace':'stored_heat','deathless_love':'afterlife','remembered_aid':'compulsion monster',
 'form_change':'foreign_tissue','form_mercy':'other_body','form_take':'other_body',
 'form_still':'other_body','form_burn':'other_body','form_life':'other_body',
 'organ_heal':'foreign_tissue medicine','relic_will':'own_will','legend_rescue':'living_song',
 'spellbound':'enchantment','pact_due':'pledged','soul_return':'captivity',
 'fiend':'passage','sealed_inside':'passage','hex':'blight monster',
 'curse_pass':'compulsion','revive':'monster','restore':'grove',
 'tin_crown':'wish','turnip':'wish'
}
# Directed reference types. Route, location, mere co-presence, age, payment
# history and unqualified "previous event" are not reasons.
LINKS=set("""cause trigger binding origin change identity evidence petition consequence response
    rescue burden source opposition contest blow result sacrifice pact strike dead price
    motive decision task vow freedom assignment lie silence proof previous memory curse
    abandoned opposition affliction support cell spirit held access witness correction
    report hostile love oath history chain need""".split())
WORK={'magic_work','magic_shift','magic_forge','magic_rescue'}
COUNTRY=set('muster army_pay war invasion crown occupation annex law_wage armistice land ransom war_end'.split())
FIGHTS={'attack','field_battle','win','sortie'}
MATERIAL=set("""kill release sacrifice banish exile shelter marry runaway defy obey jilted
    law_repay law_wage law_confess law_furnace organ_heal form_burn form_mercy form_take
    form_still form_life relic_will legend_rescue revive restore keep_bound rest_granted
    bind_freed leave_legion defy_order forced_service unbound stay_blade bind_price
    remember_aid remembered_aid deathless_love redirect wolf_answer curse_pass
    soul_return sealed_inside epic_win epic_fail judgement spare magic_rescue
    beast_return beast_refusal form_challenge law_grave cleanse reject_aid
    legend_reclaimed turnip tin_crown""".split())|WORK
DECISIONS=set("""attack sacrifice marry runaway defy obey law_repay law_wage law_strike law_confess
    law_furnace form_burn form_mercy form_take form_still keep_bound rest_granted ask_rest
    bind_struggle bind_counter leave_legion defy_order forced_service bind_price stay_blade
    remembered_aid redirect wolf_answer epic_oath judgement spare village_plea soul_return
    sealed_inside epic_win form_challenge beast_return beast_refusal cleanse reject_aid
    foster release legend_reclaimed""".split())|WORK
CHOICES=set("""beast reject consent gift reroute refuse withdraw watch forget helper retrain
    quarrel challenge seek restrained betray flee discard protect shelter""".split())
NEUTRAL=set('leg arrive depart forecast gear practice study plan outfit work fieldwork deliver delivery'.split())
# Signed interpersonal relations, used in both directions in time.
BONDS={
 'kill':-1,'rob':-1,'hex':-1,'capture':-1,'deny':-1,'jilted':-1,'harm_choice':-1,
 'maim':-1,'attack':-1,'wound':-1,'spare':1,'release':1,'marry':1,'serve':1,
 'save':1,'foster':1,'old_help':1,'form_mercy':1,'form_burn':1,'form_take':-1,'form_still':-1,
 'deathless_love':1,'wolf_answer':-1,'remembered_aid':1,'form_challenge':-1,
 'forced_service':1,'magic_forge':1,'magic_work':1,'magic_rescue':1,'magic_shift':1,
 'leave_legion':-1,'defy_order':-1,'keep_bound':-1,'reject_aid':-1,'cure':1,
}
WEIGHTS=dict(irony=36,price=26,reversal=20,reach=13,surprise=8,rarity=4,
             repeated=-6,mercy_loop=-10,coincidence=-12)
GOALS={'rich':'разбогатеть','family':'создать семью','hunt':'одолеть чудовище',
       'avenge':'отомстить','escape':'сбежать','glory':'прославиться','learn':'выучиться ремеслу',
       'serve':'поступить на службу','rule':'занять престол','revolt':'свергнуть правителя',
       'explore':'найти сокровище','master':'стать мастером','save':'спасти близкого',
       'repay':'вернуть долг','grain':'спасти деревню от голода','survive':'прокормиться'}

