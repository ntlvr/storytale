"""Порядок, в котором части мира узнают о событии (world.record_handlers)."""
import unittest
from unittest.mock import patch

from packs.fantasy.chapters import world_type
from packs.fantasy.base.courage import world


class DispatchTests(unittest.TestCase):
    def test_reentrant_event_runs_before_next_handler(self):
        """Событие, рождённое внутри обработчика, доводят до конца раньше, чем
        внешнее дойдёт до следующей части мира."""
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

        kind=type('World',(Second,First,world_type()),{})
        with patch('packs.fantasy.chapters.world_type',return_value=kind):
            w=world(1,1)
        calls.clear()
        n=w.record('outer',1,why='test')
        self.assertEqual(calls,[('first','outer'),('first','inner'),('second','inner'),('second','outer')])
        self.assertEqual(w.log[n+1].refs,{n:'source'})
