import {useEffect, useRef, useState} from 'react';
import L from 'leaflet';
import type {GeoJsonObject} from 'geojson';
import 'leaflet/dist/leaflet.css';
import type {Court} from './api';
import {courtLabel,provinceLabel} from './labels';

export default function CourtMap({courts, checkpoint, selected, onSelect}:{courts:Court[];checkpoint:number;selected:string;onSelect:(court:Court)=>void}) {
  const element = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map|null>(null);
  const points = useRef<L.LayerGroup|null>(null);
  const onPick = useRef(onSelect);
  onPick.current = onSelect;
  const [error,setError] = useState('');
  useEffect(()=>{
    if(!element.current) return;
    const instance = L.map(element.current,{zoomControl:false, preferCanvas:true, minZoom:3, maxZoom:14});
    map.current = instance;
    instance.fitBounds([[-11.5,94],[6.5,142]],{padding:[12,12]});
    L.control.zoom({position:'bottomright'}).addTo(instance);
    instance.attributionControl.setPrefix('Leaflet');
    instance.attributionControl.addAttribution('Province boundaries: BIG · office markers: institutional sources and Google Maps');
    points.current = L.layerGroup().addTo(instance);
    const abort = new AbortController();
    fetch('/api/provinces',{signal:abort.signal}).then(r=>{if(!r.ok) throw Error('Province boundaries are unavailable');return r.json();})
      .then((data:GeoJsonObject)=>{
        L.geoJSON(data,{style:{color:'#8fa6a0',weight:.7,fillColor:'#e1e9df',fillOpacity:1},
          onEachFeature:(feature, layer)=>layer.bindTooltip(provinceLabel(feature.properties?.WADMPR || null))}).addTo(instance).bringToBack();
      }).catch(e=>{if(e.name!=='AbortError')setError(e.message);});
    const observer = new ResizeObserver(()=>instance.invalidateSize());
    observer.observe(element.current);
    return ()=>{abort.abort();observer.disconnect();instance.remove();map.current=null;};
  },[]);
  useEffect(()=>{
    if(!map.current || !points.current) return;
    points.current.clearLayers();
    for(const court of courts) {
      if(court.latitude===null || court.longitude===null) continue;
      const supported = court.supported_checkpoints.includes(checkpoint);
      const active = court.court_name===selected;
      const marker = L.circleMarker([court.latitude,court.longitude],{radius:active?8:supported?4.5:3.5,
        color:active?'#152e2a':supported?'#16694f':'#7f9290',weight:active?2:1,
        fillColor:supported?'#2d9771':'#9baba6',fillOpacity:supported?.85:.6});
      const content = document.createElement('div');
      const title = document.createElement('strong');title.textContent=courtLabel(court.court_name);content.append(title);
      const text = document.createElement('p');text.textContent=supported?`Covered at day ${checkpoint}`:'Not covered at this checkpoint';content.append(text);
      const googleListing = court.coordinates_basis?.startsWith('google_maps_named_office_marker');
      const source = document.createElement('a');source.textContent=googleListing?'Google Maps office listing':'Office location source';source.href=court.coordinates_source_url || '#';source.target='_blank';source.rel='noreferrer';content.append(source);
      if(court.coordinates_basis==='google_maps_named_office_marker_best_judgment') {
        const note = document.createElement('p');note.textContent='Office location selected from competing Google Maps listings.';content.append(note);
      }
      const button = document.createElement('button');button.className='map-select';button.textContent='Select this court';button.onclick=()=>onPick.current(court);content.append(button);
      marker.bindPopup(content).bindTooltip(courtLabel(court.court_name)).addTo(points.current);
    }
  },[courts,checkpoint,selected]);
  return <><div ref={element} className="court-map" aria-label="Map of Indonesian court offices"/>{error&&<p className="error" role="alert">{error}</p>}</>;
}
