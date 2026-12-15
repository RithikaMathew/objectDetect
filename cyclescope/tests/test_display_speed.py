from unittest import TestCase
from cyclescope.service import live_speed

class DisplaySpeed(TestCase):
    def setUp(self):
        self.track = dict(id=3,source='manual',keys={'0':[0,0,4,6],'2':[4,0,8,6]})
        self.path = dict(anchor_frames=[0,2],points=[
            dict(frame=1,box=[2,0,6,6],kind='interpolated'),
            dict(frame=3,box=[6,0,10,6],kind='predicted_continuation')])
        self.state = dict(meta=dict(width=20,height=10,fps=30),analysis={'assisted_paths':{'3':self.path}})
        self.gate = dict(lines=[[[3,0],[3,9]],[[7,0],[7,9]]])

    def test_visible_path(self):
        extra = live_speed.display_path(self.state,self.track)
        subject = dict(self.track,_display_speed=extra)
        hits,notes,_ = live_speed.estimate(subject,self.state['meta'],self.gate,[],allow_gap=True)
        self.assertEqual([hits[i]['frame'] for i in (0,1)],[.5,2.5])
        self.assertIn('beyond',notes[1])
        self.assertEqual(live_speed.anchors(subject,corrections=False),[])
        self.assertNotIn('_display_speed',self.track)

    def test_priority(self):
        self.track.update(source='merged',observations=[dict(frame=2)],keys={'3':[6,0,10,6]})
        self.assertFalse(live_speed.display_path(self.state,self.track))

    def test_gap_and_bounds(self):
        self.state['analysis'] = {}
        self.track.update(assisted_path=self.path,display_gap_proposal={'boxes':[[4,8,0,12,6]]})
        self.state['meta']['width'] = 9
        extra = live_speed.display_path(self.state,self.track)
        self.assertEqual(extra[3][:3],(7.5,6,3))
        self.assertEqual(extra[4][-1],'estimated_gap')

    def test_secondary_pair(self):
        from tools.baxter_display_check import compare
        self.track.update(cls='cyclist',timing_pair_contacts={'alt':{
            '0_crossing':{'frame':1},'1_crossing':{'frame':3}}})
        self.state.update(id='fixture',tracks=[self.track],timing_gate=dict(
            self.gate,name='Baxter',image_size=[20,10],additional_pairs=[
                dict(self.gate,id='alt',distance_feet=20)]))
        rows = list(compare(self.state))
        self.assertEqual([r[3] for r in rows],[3,4])
        self.assertEqual(rows[0][7:9],[False,True])
