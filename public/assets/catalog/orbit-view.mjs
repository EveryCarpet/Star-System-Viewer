// Display only: TEME kilometers never pass through heliocentric axis transforms.
export function projectTeme(point, yaw, pitch) {
  const [x, y, z] = point;
  const u = x * Math.cos(yaw) - y * Math.sin(yaw);
  const v = x * Math.sin(yaw) + y * Math.cos(yaw);
  return [u, v * Math.cos(pitch) - z * Math.sin(pitch)];
}

export function createOrbitView(canvas) {
  const context = canvas.getContext("2d");
  let snapshot = null, yaw = 0, pitch = 0.45, zoom = 1, pointer = null;
  function draw() {
    const rect = canvas.getBoundingClientRect();
    const ratio = Math.min(2, window.devicePixelRatio || 1);
    canvas.width = Math.round(rect.width * ratio);
    canvas.height = Math.round(rect.height * ratio);
    context.scale(ratio, ratio);
    const width = rect.width, height = rect.height;
    if (!snapshot?.position_km) {
      context.fillStyle = "#a8b3b9"; context.font = "16px 'Times New Roman'";
      context.fillText("No public position to plot.", 20, 34);
      return;
    }
    const track = snapshot.track_position_km;
    const radius = snapshot.earth_reference_radius_km;
    const extent = Math.max(radius * 1.5, Math.hypot(...snapshot.position_km), ...track.map(p => Math.hypot(...p)));
    const scale = Math.min(width, height) * 0.42 / extent * zoom;
    const project = p => { const [u,v] = projectTeme(p,yaw,pitch); return [width/2 + u*scale, height/2 - v*scale]; };
    function line(points, color) {
      context.beginPath(); context.strokeStyle = color;
      points.forEach((p,i) => { const [x,y] = project(p); i ? context.lineTo(x,y) : context.moveTo(x,y); });
      context.stroke();
    }
    context.beginPath(); context.arc(width/2,height/2,radius*scale,0,2*Math.PI);
    context.fillStyle = "#102533"; context.fill(); context.strokeStyle="#6793aa"; context.stroke();
    for (let axis=0;axis<3;axis++) {
      const vector=[0,0,0]; vector[axis]=extent*0.65;
      line([[0,0,0],vector],"#334650"); const [x,y]=project(vector);
      context.fillStyle="#a8b3b9"; context.font="14px 'Times New Roman'";
      context.fillText(["+X TEME","+Y TEME","+Z TEME"][axis],x+4,y-4);
    }
    line(track,"#9a976d");
    const [x,y]=project(snapshot.position_km);
    context.beginPath(); context.arc(x,y,5,0,2*Math.PI); context.fillStyle="#edc568"; context.fill();
    context.font="16px 'Times New Roman'"; context.fillText(snapshot.record.name,x+9,y-9);
    context.fillStyle="#a8b3b9"; context.fillText("Earth",width/2-18,height/2+radius*scale-12);
    context.fillText(`100 px = ${(100/scale).toLocaleString(undefined,{maximumFractionDigits:0})} km`,16,height-16);
  }
  canvas.addEventListener("pointerdown", e => { if(e.button!==0) return; pointer=[e.clientX,e.clientY]; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener("pointermove", e => {
    if(!pointer) return; yaw+=(e.clientX-pointer[0])*0.008; pitch+=(e.clientY-pointer[1])*0.008;
    pointer=[e.clientX,e.clientY]; draw();
  });
  for(const type of ["pointerup","pointercancel","lostpointercapture"]) canvas.addEventListener(type,()=>{pointer=null;});
  canvas.addEventListener("wheel", e => { e.preventDefault(); zoom=Math.max(.3,Math.min(12,zoom*Math.exp(-e.deltaY*.001))); draw(); },{passive:false});
  new ResizeObserver(draw).observe(canvas);
  return { setSnapshot(value) {snapshot=value;draw();}, reset() {yaw=0;pitch=.45;zoom=1;draw();} };
}
