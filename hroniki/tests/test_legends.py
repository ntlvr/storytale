"""Проверяем происхождение версии, физическую встречу и пределы бессмертия."""
import unittest
from packs.fantasy.base.courage import world
from unittest.mock import patch
from packs.fantasy.chapters import world_type
from packs.fantasy.deeds.legends import audit_legends,legend_profile


class LegendTests(unittest.TestCase):
    def setUp(self):
        w=self.w=world(1,1)
        hero=self.hero=w.add(0,31,True)
        hero.values['immortality']=99
        hero.taboo=''
        self.fact=w.record('release',hero.id,1,why='save',free=2)
        self.witness=w.p[w.song_origins[self.fact].b]
        self.witness.taboo='truth'
        self.witness.career.trade='song'
        w.advance(1)

    def listener(self,site=0):
        x=self.w.add(site,28,False)
        x.simple=True
        x.taboo=''
        x.values['fame']=95
        x.traits=(6,4,9,8)
        return x

    def test_only_witnesses_here_can_tell(self):
        w=self.w
        stranger=self.listener()
        x=self.listener(1)
        self.assertFalse(w.spread_song(stranger,self.witness,self.fact))
        self.assertFalse(w.spread_song(self.witness,x,self.fact))
        w.move(x,0,0)
        heard=w.spread_song(self.witness,x,self.fact)
        self.assertEqual(w.log[heard].delta['credit'],self.hero.id)
        self.assertEqual(w.renown(self.hero),2)
        self.assertFalse(w.spread_song(self.witness,x,self.fact))
        self.assertFalse(w.spread_song(x,stranger,self.fact))
        audit_legends(w)

    def test_impostor_and_correction(self):
        w=self.w
        impostor,x=self.listener(),self.listener()
        w.spread_song(self.witness,impostor,self.fact)
        w.advance(2)
        with patch.object(w.voices,'random',return_value=.01):
            stolen=w.spread_song(impostor,x,self.fact)
        self.assertEqual(w.log[stolen].kind,'legend_stolen')
        self.assertEqual(w.renown(impostor),1)
        restored=w.spread_song(self.witness,x,self.fact)
        self.assertEqual(w.log[restored].kind,'legend_reclaimed')
        self.assertIn(stolen,w.log[restored].refs)
        self.assertEqual(w.renown(impostor),0)
        self.assertEqual(w.renown(self.hero),3)
        audit_legends(w)

    def test_false_defeat_does_not_replace_fact(self):
        w=self.w
        speaker,x=self.listener(),self.listener()
        speaker.values['fame']=5
        w.spread_song(self.witness,speaker,self.fact)
        w.advance(2)
        with patch.object(w.voices,'random',return_value=.01):
            told=w.spread_song(speaker,x,self.fact)
        self.assertTrue(w.log[told].delta['distorted'])
        self.assertFalse(w.log[told].delta['win'])
        self.assertTrue(w.song_origins[self.fact].delta['win'])
        self.assertIn(x.id,self.hero.jeers)
        audit_legends(w)

    def test_inspiration_after_death(self):
        w=self.w
        death=w.record('natural',self.hero.id,why='age',dead=self.hero.id)
        w.die(self.hero,death)
        x=self.listener()
        x.simple=False
        x.values['adventure']=99
        with patch.object(w.voices,'random',return_value=.01),patch.object(w,'seek_epic') as begin:
            told=w.spread_song(self.witness,x,self.fact)
        begin.assert_called_once()
        cause=begin.call_args.args[1]
        self.assertIn(told,w.log[cause].refs)
        self.assertTrue(w.log[told].delta['posthumous'])
        self.assertEqual(self.hero.posthumous,1)
        self.assertFalse(w.remembered(self.hero))
        audit_legends(w)

    def test_lives_only_while_remembered(self):
        w=self.w
        self.assertFalse(w.remembered(self.hero))
        for i in range(11):
            x=self.listener()
            w.spread_song(self.witness,x,self.fact)
            if i<2:
                w.move(x,i+1,0)
        self.assertTrue(self.hero.remembered_by_song)
        saved=w.remembered(self.hero,reason='hunger')
        self.assertEqual(w.log[saved].kind,'legend_rescue')
        for i in list(self.hero.admirers):
            if i!=self.witness.id:
                w.forget_version(i,self.fact)
        self.assertTrue(w.remembered(self.hero))
        w.forget_version(self.witness.id,self.fact)
        self.assertFalse(w.remembered(self.hero))
        self.assertFalse(self.hero.remembered_by_song)
        self.assertEqual(w.hits['legend_lost'],1)
        self.assertTrue(legend_profile(w.p[w.beasts[0]]))
        audit_legends(w)


if __name__=='__main__':
    unittest.main()
