"""Цены и торги мира с ремёслами. Цена материала образуется в конкуренции
всех покупателей, включая два заказа одного профиля. Новую ковку разрешаем
только при существующем платёжеспособном спросе. Решения пишутся в журнал
во время моделирования. Чтение хроник никак на них не влияет.
"""
from collections import Counter
from dataclasses import replace
from engine.model import because


def auction(ask,offers):
    """Заявка содержит потолок цены, жребий, покупателя и назначение.
    Для единственной заявки цена равна запросу. Иначе выигрывает лучшая
    ставка с шагом в монету над второй, в пределах собственного потолка."""
    bids=sorted((b for b in offers if b[0]>=ask),key=lambda b:b[:2],reverse=True)
    if not bids:
        return None
    runner=bids[1][0] if len(bids)>1 else 0
    return bids,min(bids[0][0],max(ask,runner+1))


class Market:
    def can_work(self,x):
        # Earlier worlds apply only their own per-order restrictions.
        return True

    def paid_escort(self,x):
        return True

    def job_pay(self,x):
        # Заказ разовой работы, от 5 до 15 монет при обычной цене хлеба.
        return self.d.JOB_PAY*(50+x.career.rank)//100

    def provisions(self,x,days):
        return 0 if x.beast or 'bread' in x.goods else (days or 0)*self.d.LOAF

    def contract(self,z,danger,days):
        """Фиксированная цена одного похода, независимо от кошелька заказчика.
        Боец получает оплату до выступления, а затем сам покупает припасы.
        Расстояние оцениваем пешком, туда и обратно. Добыча сверх цены.
        """
        rate=3+int(self.strength(z)//5)
        if z.career.trade in ('guard','hunting','magic','scout'):
            rate+=z.career.rank//40
        rate*=self.d.LOAF
        return dict(muster=7*rate,risk=max(1,round(danger*2))*self.d.LOAF,
                    march=2*days*rate,food=self.provisions(z,2*days))

    def price(self,x,kind,y=None):
        s=self.s[x.home]
        job=self.d.JOB_PAY
        war=int(bool(self.g[x.clan].war))
        # Провал урожая повышает цену сезонного запаса. До первого урожая
        # пользуемся нормой конкретного места, а не средним по миру.
        if kind=='loaf':
            return self.d.LOAF
        if kind=='buy':
            deficit=len(s.people)-s.crop
            return max(10,min(28,14+deficit//2))*self.d.LOAF
        if kind=='land':
            return job*(16+s.food//5+min(8,len(s.people)//5)-2*war)
        if kind=='ordinary':
            return job*(4+war+int(len(self.iron)<4))
        if kind=='trade':
            return self.d.RELIC_PRICE[next(iter(y.goods))]
        if kind in ('bribe','ransom'):
            return job*((3 if kind=='bribe' else 6)+2*war+min(6,x.skills[3]//2))
        raise ValueError(kind)

    def budget(self,x):
        # Оставляем деньги на еду и на ещё не погашенные долги живым людям.
        debts=sum(v[0] for i,v in x.debts.items() if self.p[i].alive)
        return max(0,x.money-debts-self.price(x,'buy'))

    def upkeep(self,workers):
        """Богатые хозяйства тратят часть свободного остатка на содержание.
        Для горожан с накоплениями меньше двух участков расход равен нулю.
        Не прибавляем эти деньги казне, иначе они усилили бы гарнизон."""
        for x in workers:
            excess=max(0,x.money-2*self.price(x,'land'))
            x.spend(excess//25)
        cash=sorted(x.money for x in workers)
        if cash:
            self.wealth.append((self.t//4+1,cash[len(cash)//2],cash[9*len(cash)//10],cash[-1]))

    def ordinary_orders(self,workers):
        """Раз в десятилетие можно улучшить одну вещь у доступного мастера.
        Простой металл входит в стоимость заказа. Склад высококачественного
        металла предназначен для исключительных изделий."""
        makers=[x for x in workers if x.career.trade=='forging' and x.career.rank>=25
                and self.station(x) is not None and self.busy.get(x.id,0)<=self.t]
        self.market.shuffle(makers)
        for x in workers:
            if not makers:
                break
            if not (x.service or x.career.trade in ('guard','hunting','magic') or x.money>self.price(x,'land')):
                continue
            if self.last_order.get(x.id,0)>self.t:
                continue
            price=self.price(x,'ordinary')
            if self.budget(x)<price:
                continue
            smith=min((z for z in makers if z.id!=x.id and self.distance(x,z.home)<=2),
                      key=lambda z:self.distance(x,z.home),default=None)
            if smith is None:
                continue
            order=self.commission(x,smith)
            if not order:
                continue
            slot,item=order
            price*=2**(item.quality-1)
            if self.budget(x)<price:
                continue
            fee=max(price//2,self.d.JOB_PAY+smith.career.rank//50)
            n=self.record('outfit',smith.id,x.id,why='equipment',loc=smith.home,
                          refs=because((smith.career.last,'practice'),(x.oath,'oath')),
                          price=price,slot=slot,item=item.name,quality=item.quality,
                          wage=fee,supplies=price-fee)
            x.spend(price)
            smith.receive(fee,n)
            # Рядовой металл, дерево, уголь и работа подмастерьев уходят
            # в фоновое хозяйство. Как и при покупке еды, это расход.
            if smith.home!=x.home:
                self.ship(x,smith.home,n,upgrade=(slot,replace(item,source=n)))
            else:
                x.equipment[slot]=replace(item,source=n)
            self.last_order[x.id]=self.t+40
            makers.remove(smith)

    def material_floor(self,lot,seller,available):
        # Одновременные предложения снижают запрос на сырьё, а война
        # увеличивает спрос. Дорога учитывается отдельно в заявке.
        base=self.d.RARE_BASE[lot.kind]
        return max(3,base+seller.traits[2]*2+20*bool(self.g[seller.clan].war)
                   -min(base//2,15*(available-1)))

    def blade_cost(self,raw,stock):
        # Сталь оплачивается отдельно. Оценка труда — три года мастера
        # сотого уровня. Это его доход,
        # второй раз со счёта его не списываем. Премия за редкость снижается
        # с ростом числа сохранившихся клинков, включая временно бесхозные.
        steel=self.d.MINERAL_COST+max(0,6-len(self.iron))
        labour=self.d.FORGE_YEARS*self.d.MASTER_YEAR
        rarity=round(self.d.RARE_PREMIUM/(1+stock*.35))
        return dict(raw=raw,steel=steel,labour=labour,rarity=rarity)

    def demand(self,x,need,stock):
        # Выгода для претендента зависит от цели, отваги и войны.
        # Долговечный клинок в обращении конкурирует с новым заказом.
        # Снижение готовности платить быстрее падения премии, поэтому
        # при насыщении рынка заказы перестают покрывать затраты.
        war=bool(self.known_war(x))
        value=self.d.JOB_PAY*(100+need[0]*57+war*220)
        return round(value/(1+.28*stock+.12*stock*stock))

    def customers(self,smith,excluded):
        bids=[]
        for x,use in self.weapon_needs:
            if (x.id in (smith.id,excluded) or self.has_weapon_order(x)
                    or x.id in self.trips or not x.alive or x.prisoner):
                continue
            dist=self.distance(x,smith.home)
            if dist>6:
                continue
            offer=min(self.arm_budget(x),self.demand(x,use,self.counts['blade'])-dist)
            if offer>0:
                bids.append((offer,self.market.random(),x,use))
        return bids

    def settle_sale(self,lot,seller,winner,bids,ask,price,costs=None):
        cap,_,buyer,use=winner
        refs=because((lot.last,'held'),(use[3],'need'))
        # Отдельно отмечаем конкуренцию за несовместимые способы применения.
        # Цену определяет вторая по сумме ставка, кем бы ни был её автор.
        rival=next((v for v in bids[1:] if v[3][1]!=use[1]),None)
        if rival:
            losing,_,other,request=rival
            refused=self.record('outbid',other.id,seller.id,buyer.id,why=request[1],
                refs=because((lot.last,'held'),(request[3],'need')),loc=seller.home,
                lot=lot.id,price=losing,purpose=use[1],target=request[2])
            refs[refused]='competition'
            self.counts['contests']+=1
        assert seller.id!=buyer.id
        before=buyer.money
        if lot.kind=='blade':
            assert price<=self.arm_budget(buyer)
            sources,royal=self.arm_payment(buyer,price)
        else:
            assert price<=self.budget(buyer)
            sources,royal=buyer.spend(price),0
        refs.update({q:'funds' for q in sources if q and q not in refs})
        n=self.record('sale',seller.id,buyer.id,use[2],loc=seller.home,why=use[1],
                      refs=refs,lot=lot.id,price=price,material=lot.kind,ask=ask,limit=cap,
                      second=bids[1][0] if len(bids)>1 else 0,bidders=len(bids),
                      funds=sources,before=before,after=buyer.money,royal=royal,costs=costs,
                      profession=buyer.job,stock=self.counts['blade'])
        origin=self.log[lot.source].loc if costs else seller.home
        remote=buyer.home!=origin
        self.transfer(lot,buyer,n,remote)
        fee=0
        if remote:
            fee=self.ship(buyer,origin,n,lot=lot,use=use,price=price)
        self.log[n].delta['freight']=fee
        seller.receive(price-fee,n)

    def deliver(self,smith,lot,use,orders,raw):
        """В новом заказе заказчик, продавец материала и кузнец различны.
        Удалённый заказ ждёт физического получения материала."""
        if lot.id in self.freight:
            return
        place=self.production_site(smith,use[1])
        if place is None:
            return
        if place!=smith.home:
            self.depart(smith,place,'craft',lot.id,refs=because((lot.last,'material')))
            return
        if use[1]!='blade':
            self.make(smith,lot,use)
            return
        costs=self.blade_cost(raw,self.counts['blade'])
        ask=sum(costs.values())
        bids,price=auction(ask,orders)
        # В момент сделки мастер уже купил сырьё. Сталь идёт из общей
        # плавильни. Если горняк уже умер, плата идёт в казну округа.
        ore=self.iron[0]
        smith.spend(costs['steel'])
        group=self.g[self.s[self.log[ore].loc].group]
        miner=self.p[self.log[ore].a]
        if miner.alive:
            miner.receive(costs['steel'],ore)
        else:
            group.treasury+=costs['steel']
        sword=self.make(smith,lot,use)
        assert sword and sword.parent==lot.id
        self.settle_sale(sword,smith,bids[0],bids,ask,price,costs)

    def fair(self,workers):
        """Сначала перепродаются лишние существующие клинки. Если есть
        заказы на новые, кузнец резервирует стоимость стали перед торгами."""
        self.upkeep(workers)
        self.ordinary_orders(workers)
        self.weapon_needs=[(x,use) for x in workers if (use:=self.weapon_need(x))]
        lots=[l for l in self.goods.values() if not l.used and not l.equipped and l.owner
              and l.id not in self.freight and l.owner not in self.trips
              and not self.p[l.owner].prisoner and self.t-self.p[l.owner].born>=60]
        available=Counter(l.kind for l in lots)
        for lot in sorted(lots,key=lambda l:l.kind!='blade'):
            seller=self.p[lot.owner]
            if not self.present(seller.id):
                continue
            if lot.kind=='blade':
                ask=sum(self.blade_cost(self.d.RARE_BASE['horn'],self.counts['blade']).values())
                outcome=auction(ask,self.customers(seller,0))
                if outcome:
                    bids,price=outcome
                    self.settle_sale(lot,seller,bids[0],bids,ask,price)
                continue
            ask=self.material_floor(lot,seller,available[lot.kind])
            offers=[]
            orders={}
            for x in [seller,*workers]:
                if x.id!=seller.id and self.budget(x)<ask:
                    continue
                use=self.use_for(x,lot)
                if not use:
                    continue
                dist=self.distance(x,seller.home)
                if dist>6:
                    continue
                offer=min(self.budget(x),use[0]-dist//2)
                if use[1]=='blade':
                    costs=self.blade_cost(0,self.counts['blade'])
                    clients=self.customers(x,seller.id)
                    cap=max((v[0] for v in clients),default=0)-sum(costs.values())
                    if cap<ask or self.budget(x)<costs['steel']:
                        continue
                    # Прибыль от продажи должна покрывать всю цепочку.
                    offer=min(cap,self.budget(x)-costs['steel'],use[0]*32-dist)
                    orders[x.id]=clients
                if x.id==seller.id:
                    last=self.log[lot.last]
                    raw=last.delta['price'] if last.kind=='sale' else ask
                    if use[1]=='blade' and not auction(sum(self.blade_cost(raw,self.counts['blade']).values()),clients):
                        continue
                    self.deliver(x,lot,use,orders.get(x.id),raw)
                    break
                if offer>=ask:
                    offers.append((offer,self.market.random(),x,use))
            else:
                outcome=auction(ask,offers)
                if outcome:
                    bids,price=outcome
                    _,_,buyer,use=bids[0]
                    self.settle_sale(lot,seller,bids[0],bids,ask,price)
                    self.deliver(buyer,lot,use,orders.get(buyer.id),price)
            if lot.used:
                available[lot.kind]-=1
