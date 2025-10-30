function getCookie(name) {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop().split(';').shift();
}

document.addEventListener('DOMContentLoaded', function() {
  const btn = document.getElementById('generatePptBtn');
  if (!btn) return;
  btn.addEventListener('click', async () => {
    const status = document.getElementById('pptStatus');
    const prompt = document.getElementById('ppt_prompt').value.trim();
    if (!prompt) { status.textContent = 'Enter prompt'; return; }
    status.textContent = 'Generating...';
    try {
      const resp = await fetch('/generate_ppt/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({ prompt })
      });
      const data = await resp.json();
      if (!resp.ok) {
        status.textContent = 'Error: ' + (data.error || resp.statusText);
        return;
      }
      // For now, show generated content and redirect to review to save as a paper if desired
      const content = data.content || '';
      status.textContent = 'Generated — opening review...';
      const form = document.createElement('form');
      form.method = 'POST'; form.action = '/review/'; form.style.display = 'none';
      const csrf = document.createElement('input'); csrf.type = 'hidden'; csrf.name = 'csrfmiddlewaretoken'; csrf.value = getCookie('csrftoken'); form.appendChild(csrf);
      const input = document.createElement('input'); input.type = 'hidden'; input.name = 'content'; input.value = content; form.appendChild(input);
      document.body.appendChild(form); form.submit();
    } catch (err) {
      console.error(err); status.textContent = 'Error';
    }
  });

  const downloadBtn = document.getElementById('downloadPptBtn');
  if (downloadBtn) {
    downloadBtn.addEventListener('click', async () => {
      const status = document.getElementById('pptStatus');
      const prompt = document.getElementById('ppt_prompt').value.trim();
      if (!prompt) { status.textContent = 'Enter prompt'; return; }
      status.textContent = 'Generating PPTX...';
      try {
        const resp = await fetch('/generate_pptx_download/', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
          },
          body: JSON.stringify({ prompt })
        });
        if (!resp.ok) {
          const data = await resp.json().catch(()=>({}));
          status.textContent = 'Error: ' + (data.error || resp.statusText);
          return;
        }
        const blob = await resp.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        // Try to get filename from content-disposition
        const cd = resp.headers.get('content-disposition') || '';
        let fname = 'slides.pptx';
        const m = /filename\*?=([^;]+)/i.exec(cd);
        if (m && m[1]) fname = m[1].replace(/UTF-8''/i, '').replace(/"/g, '').trim();
        a.download = fname;
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);
        status.textContent = 'Download started';
      } catch (err) {
        console.error(err); status.textContent = 'Error generating PPTX';
      }
    });
  }
});
