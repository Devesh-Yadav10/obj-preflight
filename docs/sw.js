// Only the static application shell. Never cache files, blob URLs or arbitrary queries.
const prefix='meshpilot-workbench-',version=prefix+'060-3';
const paths=('index.html guide.html repair.html glb-optimizer.html obj-polygon-reducer.html gltf-to-glb.html roblox-mesh-optimizer.html blender-mesh-checker.html mesh-repair.html app.js optimize.js viewer.js demo.js geometry.js gltf.js io.js jobs.js model.js theme.css tools.css manifest.webmanifest meshpilot.svg').split(' ');
const urls=paths.map(name=>new URL(name,self.registration.scope).href);
self.addEventListener('install',event=>event.waitUntil(
  caches.open(version).then(cache=>cache.addAll(urls.map(url=>new Request(url,{cache:'reload',credentials:'omit'}))))
));
self.addEventListener('activate',event=>event.waitUntil(
  caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith(prefix)&&k!==version).map(k=>caches.delete(k))))
));
self.addEventListener('fetch',event=>{
  if(event.request.method!=='GET')return;
  const url=new URL(event.request.url);
  if(url.search&&!/^\?v=0\.(5|6)\.0(?:-tools)?$/.test(url.search))return;
  url.search='';url.hash='';
  const key=url.href===self.registration.scope?urls[0]:url.href;
  if(!urls.includes(key))return;
  event.respondWith(caches.open(version).then(cache=>cache.match(key)).then(hit=>hit||fetch(event.request)));
});
