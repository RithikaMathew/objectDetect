import copy
from cyclescope.service import review_payload,repository


def test_projection_preserves_display_rows_and_keeps_originals(monkeypatch):
    monkeypatch.setattr(repository,'analyze',lambda state,include_interactions: {'speeds':{'1':{'median_mph':9}},'speed_diagnostics':{'1':{'reason':'saved crossing','action':'inspect','large_detail':[1,2]}}})
    obs={'frame':'2','foot_x':'11.25','foot_y':'20','coasted':'1','predicted':False,'track_id':'original','time':'0.03'}
    state={'id':'test','meta':{'fps':30},'tracks':[{'id':1,'cls':'cyclist','boxes':[[1,1,2,3,4]],'observations':[obs],'keys':{'1':[1,2,3,4]}},{'id':2,'cls':'car','boxes':[[0,1,2,3,4],[1,2,3,4,5]],'observations':[obs]}],'analysis':{'speeds':{},'events':[{'key':'old'}],'assisted_paths':{'1':{'points':[{'frame':2,'box':[1.25,2,3,4],'kind':'interpolated'}]},'2':{'points':[{'frame':2,'box':[1,2,3,4]}]}}},'review_audit':[{'before':'original'}],'track_merge_history':[{'id':'merge','before':{'tracks':'large'},'source_id':2,'target_id':1}]}
    original=copy.deepcopy(state)
    out=review_payload.payload(state,{'lines':[]})
    assert state==original
    assert out['analysis']['speeds']['1']['median_mph']==9
    assert out['analysis']['interactions_pending'] and out['analysis']['events']==[]
    assert out['tracks'][0]['observations']['_columns']==['frame','foot_x','foot_y','coasted','predicted']
    assert out['tracks'][0]['observations']['_rows'][0]==['2','11.25','20','1',False]
    assert out['tracks'][1]['geometry_loaded'] is False
    assert len(out['tracks'][1]['boxes'])==1
    assert '2' not in out['analysis']['assisted_paths']
    assert 'before' not in out['track_merge_history'][0] and 'review_audit' not in out
    assert out['analysis']['speed_diagnostics']['1']=={'reason':'saved crossing','action':'inspect'}
    vehicles=review_payload.payload(state,None,{'car'})
    assert vehicles['tracks'][1]['boxes']==state['tracks'][1]['boxes']
    assert vehicles['tracks'][1]['geometry_loaded']


def test_rider_deep_link_loads_only_the_selected_geometry(monkeypatch):
    analyzed=[]
    def analyze(state,include_interactions):
        analyzed.extend(t['id'] for t in state['tracks'])
        return {'speed_status':{'17':'inspect crossing'}}
    monkeypatch.setattr(repository,'analyze',analyze)
    state={'id':'test','meta':{'fps':30},'tracks':[
        {'id':17,'cls':'cyclist','boxes':[[20,1,2,3,4]]},
        {'id':18,'cls':'cyclist','boxes':[[30,1,2,3,4],[31,2,3,4,5]]}],
        'analysis':{'speed_status':{'18':'separate rider'}}}
    out=review_payload.payload(state,{'lines':[]},rider_id=17)
    assert analyzed==[17]
    assert [t['geometry_loaded'] for t in out['tracks']]==[True,False]
    assert out['analysis']['speed_status']=={'17':'inspect crossing'}
    assert '18' in state['analysis']['speed_status']
