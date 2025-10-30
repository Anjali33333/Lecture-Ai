function getCookie(name) {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop().split(';').shift();
}

// 🔧 Helper: strip markdown symbols (*, #, etc.)
function stripMarkdown(text) {
  if (!text) return "";
  return text
    .replace(/[*_~`#>-]+/g, "")        // remove markdown symbols (*, **, #, etc.)
    .replace(/\[(.*?)\]\(.*?\)/g, "$1") // convert [text](link) → text
    .replace(/\n{2,}/g, "\n\n")        // normalize extra newlines
    .trim();
}

// Wait for the DOM to be fully loaded
document.addEventListener('DOMContentLoaded', function() {
  const generateBtn = document.getElementById('generateBtn');
  if (!generateBtn) {
    console.error('Generate button not found');
    return;
  }

  generateBtn.addEventListener('click', async () => {
    const status = document.getElementById('status');

    const prompt = (document.getElementById('prompt').value || '').trim();
    const courseOutcome = (document.getElementById('courseOutcome').value || '').trim();
    
    if (!prompt) {
      status.textContent = 'Please enter prompt instructions for the question paper.';
      return;
    }
    status.textContent = 'Generating...';

    try {
      const resp = await fetch('/generate/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({ prompt, courseOutcome })
      });
      const data = await resp.json();

      if (!resp.ok) {
        let errorMsg = 'Error: ' + (data.error || resp.statusText);
        if (data && typeof data === 'object') {
          errorMsg += '\n' + JSON.stringify(data, null, 2);
        }
        status.textContent = errorMsg;
        console.error('Backend error:', data);
        return;
      }

      // Clean the content before using it
      const cleanContent = stripMarkdown(data.content);

      // Show brief status and then post to review
      status.textContent = 'Generated — opening review...';

      const form = document.createElement('form');
      form.method = 'POST';
      form.action = '/review/';
      form.style.display = 'none';

      const csrf = document.createElement('input');
      csrf.type = 'hidden'; csrf.name = 'csrfmiddlewaretoken';
      csrf.value = getCookie('csrftoken');
      form.appendChild(csrf);

      const content = document.createElement('input');
      content.type = 'hidden'; content.name = 'content';
      content.value = cleanContent;
      form.appendChild(content);

      document.body.appendChild(form);
      form.submit();

    } catch (error) {
      console.error('Error:', error);
      if (status) {
        status.textContent = 'An error occurred. Please try again.';
      }
    }
  });
});
