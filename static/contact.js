// Builds an email from the form and opens it in the visitor's own email app.
{
  const form = document.getElementById('contact');
  const after = document.getElementById('after');

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    const name = form.elements.name.value.trim();
    const subject = form.elements.subject.value.trim();
    const message = form.elements.message.value.trim();
    const body = `${message}\n\n${name}`.replace(/\r?\n/g, '\r\n'); // email line breaks
    const to = form.dataset.email;

    const link = document.createElement('a');
    link.href = `mailto:${to}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
    link.click();

    // Some computers have no email app set up, so offer two other ways.
    const gmail = document.createElement('a');
    gmail.href = 'https://mail.google.com/mail/?view=cm&fs=1' +
      `&to=${encodeURIComponent(to)}&su=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
    gmail.target = '_blank';
    gmail.rel = 'noopener';
    gmail.textContent = 'open it in Gmail';

    const copy = document.createElement('button');
    copy.type = 'button';
    copy.className = 'link';
    copy.textContent = 'copy the message';
    copy.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(body);
        copy.textContent = 'message copied';
      } catch {
        copy.textContent = 'copying was blocked, so select the text above';
      }
    });

    const line = document.createElement('p');
    line.append('Your email app should now have the message ready to send. If nothing opened, ',
      gmail, ' or ', copy, ` and send it to ${to}.`);
    after.replaceChildren(line);
  });
}
