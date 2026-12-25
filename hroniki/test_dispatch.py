import unittest

from chapters import world_type
from packs.fantasy.world import record_handlers


class DispatchTests(unittest.TestCase):
    def test_order_and_optional_handlers(self):
        original=record_handlers(world_type(12))
        current=record_handlers(world_type(13))
        handlers=[fn.__qualname__.split('.')[0] for fn in current['kill']]
        self.assertEqual(handlers,['EpicMixin','HeroMixin','LegendMixin','RelicMixin'])
        self.assertEqual(original['kill'],current['kill'][:-1])
        self.assertEqual(record_handlers(world_type(13,('relics',)))['kill'],original['kill'])

    def test_reentrant_event_runs_before_next_handler(self):
        calls=[]
        class First:
            record_kinds={'outer','inner'}
            def after_record(self,e):
                calls.append(('first',e.kind))
                if e.kind=='outer':
                    self.record('inner',1,why='test',refs={e.id:'source'})
        class Second:
            record_kinds={'outer','inner'}
            def after_record(self,e):
                calls.append(('second',e.kind))
        class World(Second,First,world_type(13)):
            pass
        w=World(1)
        n=w.record('outer',1,why='test')
        self.assertEqual(calls,[('first','outer'),('first','inner'),('second','inner'),('second','outer')])
        self.assertEqual(w.log[n+1].refs,{n:'source'})
