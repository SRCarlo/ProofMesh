import type { Config } from "tailwindcss";
const config: Config = {content:["./app/**/*.{ts,tsx}","./components/**/*.{ts,tsx}"],theme:{extend:{colors:{ink:"#101b2e",muted:"#63758b",mesh:"#087f73",canvas:"#f1f5f8"},boxShadow:{panel:"0 2px 10px #15284209"}}},plugins:[]};export default config;
