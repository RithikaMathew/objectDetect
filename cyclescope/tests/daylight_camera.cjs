const assert=require('node:assert/strict');
(async()=>{const {daylightCameras,cameraHour}=await import('../frontend/src/daylightCamera.js');
const jobs=[{id:'night',recording_clock:'2019-11-12T00:00:00'},{id:'am',recording_clock:'2019-11-12T09:15:00'},{id:'pm',recording_clock:'2019-11-12T13:00:00'},{id:'unknown',name:'unknown'}];
assert.equal(daylightCameras(jobs)[0].id,'pm');assert.equal(cameraHour(jobs[1]),9.25);assert.equal(jobs[0].id,'night');assert.equal(cameraHour({name:'Location · 2019-11-12 12:45–13:00'}),12.75);console.log('Daylight preference tests passed');})();
