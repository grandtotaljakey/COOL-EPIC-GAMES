(() => {
  const install = () => {
    if (document.getElementById('arcade-tools')) return;
    const shell = document.createElement('aside');
    shell.id = 'arcade-tools';
    shell.setAttribute('aria-label', 'Game library controls');
    Object.assign(shell.style, {position:'fixed',top:'6px',right:'6px',zIndex:'2147483647',fontFamily:'system-ui,sans-serif',display:'flex',alignItems:'flex-start',gap:'5px'});
    const menu = document.createElement('div');
    function makeButton(text){
      const b=document.createElement('button');b.type='button';b.textContent=text;
      Object.assign(b.style,{font:'600 12px system-ui,sans-serif',color:'#f5f5f5',background:'#20242c',border:'1px solid #68717d',borderRadius:'7px',cursor:'pointer',padding:'7px 10px'});
      return b;
    }
    const label=makeButton('Library ▾');
    label.setAttribute('aria-expanded','false');
    const back=makeButton('Return to library');
    const full=makeButton('Fullscreen');
    menu.hidden=true;
    Object.assign(menu.style,{padding:'5px',background:'#101318',borderRadius:'8px',boxShadow:'0 2px 14px #0009'});
    menu.append(back,full);
    label.onclick=()=>{menu.hidden=!menu.hidden;label.setAttribute('aria-expanded',String(!menu.hidden));};
    const root=new URL('../../', location.href);
    back.onclick=()=>{
      if(confirm('Save your progress using the game’s save controls before returning. Return to the library?')) location.assign(root.href);
    };
    full.onclick=async()=>{
      try{
        if(document.fullscreenElement) await document.exitFullscreen();
        else await document.documentElement.requestFullscreen();
      }catch{alert('Fullscreen is unavailable in this browser.');}
    };
    document.addEventListener('fullscreenchange',()=>full.textContent=document.fullscreenElement?'Exit fullscreen':'Fullscreen');
    ['pointerdown','pointerup','click','keydown','keyup'].forEach(type=>shell.addEventListener(type,event=>event.stopPropagation()));
    shell.append(menu,label);document.body.append(shell);
  };
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',install,{once:true}); else install();
})();
