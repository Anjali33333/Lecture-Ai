function getCookie(name) {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop().split(';').shift();
}

document.addEventListener('DOMContentLoaded', function() {
  const form = document.getElementById('pptGenForm');
  const status = document.getElementById('pptStatus');
  if (!form) return;

  form.addEventListener('submit', async function(e) {
    e.preventDefault();
    status.textContent = '';
    const topic = document.getElementById('pptTopic').value.trim();
    const style = document.getElementById('pptStyle').value;
    const slides = parseInt(document.getElementById('pptSlides').value, 10) || 10;
    if (!topic) { status.textContent = 'Please enter a topic or text.'; return; }
    status.textContent = 'Generating presentation...';
    try {
      const resp = await fetch('/generate_pptx_modern/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({ topic, style, slides })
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
      a.download = 'presentation.pptx';
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      status.textContent = 'Download started!';
    } catch (err) {
      console.error(err); status.textContent = 'Error generating PPTX.';
    }
  });
});
