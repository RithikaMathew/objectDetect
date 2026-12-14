const inferred=value=>['1','true','yes'].includes(String(value).toLowerCase());

function crossingOnSegment(a,b,line){
  const [[x,y],[endX,endY]]=line;
  const dx=endX-x,dy=endY-y;
  const side=p=>dx*(p.foot_y-y)-dy*(p.foot_x-x);
  const first=side(a),second=side(b);
  if(first===second||first*second>0)return null;
  const fraction=first/(first-second);
  const hitX=Number(a.foot_x)+fraction*(b.foot_x-a.foot_x);
  const hitY=Number(a.foot_y)+fraction*(b.foot_y-a.foot_y);
  const along=((hitX-x)*dx+(hitY-y)*dy)/(dx*dx+dy*dy);
  return along>=0&&along<=1?Number(a.frame)+fraction*(b.frame-a.frame):null;
}

function boxTouchesSegment([,left,top,right,bottom],[[x,y],[endX,endY]]){
  let start=0,end=1;
  for(const [origin,delta,min,max] of [[x,endX-x,left,right],[y,endY-y,top,bottom]]){
    if(delta===0){
      if(origin<min||origin>max)return false;
      continue;
    }
    const a=(min-origin)/delta,b=(max-origin)/delta;
    start=Math.max(start,Math.min(a,b));
    end=Math.min(end,Math.max(a,b));
  }
  return start<=end;
}

export function observedTimingPair(track,pairs){
  const observations=(track?.observations||[]).filter(row=>
    !row.point_source&&!['coasted','predicted','interpolated'].some(key=>inferred(row[key]))
    &&[row.frame,row.foot_x,row.foot_y].every(value=>value!=null&&Number.isFinite(Number(value))))
    .sort((a,b)=>a.frame-b.frame);
  const matches=pairs.flatMap((pair,index)=>{
    const crossings=pair.lines.map(line=>{
      const hits=[];
      for(let i=1;i<observations.length;i++){
        const a=observations[i-1],b=observations[i],gap=b.frame-a.frame;
        if(gap<=0||gap>3)continue;
        const frame=crossingOnSegment(a,b,line);
        if(frame!=null&&(hits.length===0||Math.abs(frame-hits.at(-1))>1e-6))hits.push(frame);
      }
      return hits;
    });
    return crossings.every(hits=>hits.length===1)&&Math.abs(crossings[0][0]-crossings[1][0])>1
      ?[index===0?'':pair.id]:[];
  });
  if(matches.length)return matches.length===1?matches[0]:null;

  // Boxes can identify the zone when ground-contact observations begin after
  // the entrance or end before the exit. They do not supply crossing times.
  if(!track||track.geometry_loaded===false)return null;
  const boxes=track.boxes||[];
  const boxMatches=pairs.flatMap((pair,index)=>{
    const [first,second]=pair.lines.map(line=>boxes.filter(box=>boxTouchesSegment(box,line)));
    if(!first.length||!second.length)return [];
    const separated=Number(first.at(-1)[0])<Number(second[0][0])||
      Number(second.at(-1)[0])<Number(first[0][0]);
    return separated?[index===0?'':pair.id]:[];
  });
  return boxMatches.length===1?boxMatches[0]:null;
}
