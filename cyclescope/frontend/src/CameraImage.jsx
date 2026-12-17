import {useEffect,useRef,useState} from 'react';
export default function CameraImage({src,render,onPoint,onDragStart,placing=false}){
 const image=useRef(null),canvas=useRef(null),[loaded,setLoaded]=useState(false),[error,setError]=useState(false),[retry,setRetry]=useState(0);
 useEffect(()=>{setLoaded(false);setError(false);},[src]);
 useEffect(()=>{const img=image.current,c=canvas.current;if(!loaded||!img||!c)return;function draw(){const box=img.getBoundingClientRect();c.width=Math.round(box.width);c.height=Math.round(box.height);render?.(c.getContext('2d'),0,c.width/img.naturalWidth,c.height/img.naturalHeight);}draw();const observer=new ResizeObserver(draw);observer.observe(img);return()=>observer.disconnect();},[render,loaded]);
 const gesture=useRef(null);
 function coords(e){
   const box=e.currentTarget.getBoundingClientRect(),img=image.current;
   const scale=[box.width/img.naturalWidth,box.height/img.naturalHeight];
   return {point:[(e.clientX-box.left)/scale[0],(e.clientY-box.top)/scale[1]],scale};
 }
 function down(e){
   if(!e.isPrimary||e.button!==0)return;
   const {point,scale}=coords(e);
   gesture.current={id:e.pointerId,point,scale,move:onDragStart(point,scale,e.pointerType)};
   e.currentTarget.setPointerCapture(e.pointerId);
 }
 function update(e,end=false){
   const g=gesture.current;
   if(!g||e.pointerId!==g.id)return;
   const {point}=coords(e);
   if(Math.hypot(...point.map((v,i)=>(v-g.point[i])*g.scale[i]))>=3)g.moved=true;
   if(g.moved&&g.move)g.move(point);
   if(end){
     gesture.current=null;
     if(!g.moved&&!g.move)onPoint?.(g.point);
   }
 }
 const handlers=onDragStart?{
   onPointerDown:down,onPointerMove:e=>update(e),onPointerUp:e=>update(e,true),
   onLostPointerCapture:e=>{if(gesture.current?.id===e.pointerId)gesture.current=null;}
 }:{onClick:e=>onPoint?.(coords(e).point)};
 return <div><div style={{position:'relative',lineHeight:0}}><img ref={image} src={`${src}${retry?'?retry='+retry:''}`} alt="Camera reference frame for drawing timing lines and road segments" onLoad={()=>{setError(false);setLoaded(true);}} onError={()=>{setError(true);setLoaded(false);}} style={{display:'block',width:'100%',height:'auto'}}/>{loaded&&<canvas ref={canvas} aria-label="Camera drawing surface" style={{position:'absolute',inset:0,width:'100%',height:'100%',touchAction:onDragStart?'none':undefined,cursor:placing||!onDragStart?'crosshair':'grab'}} {...handlers}/>}</div>{!loaded&&!error&&<p role="status">Loading camera picture…</p>}{error&&<p role="alert">Picture unavailable. Reconnect HiPerGator if needed. <button className="btn" onClick={()=>{setError(false);setRetry(n=>n+1);}}>Retry picture</button></p>}</div>;
}
