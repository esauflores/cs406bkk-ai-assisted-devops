// Run in a tutorial or challenge page with:
//   misu-ai-browser eval --file=extract-description.js
// Returns {title, url, html}: the HTML of the description only
// (no header, no "About the author", no "More tutorials").
const h1 = document.querySelector("h1");
let box = h1;
while (box.parentElement && !box.parentElement.querySelector("h2, h3, pre, ol, ul, p ~ p")) box = box.parentElement;
// Climb until the block holds the body text but not the footer.
while (box.parentElement && !/ABOUT THE AUTHOR|MORE (TUTORIALS|CHALLENGES)/i.test(box.parentElement.innerText) && box.parentElement.innerText.length < 200000) box = box.parentElement;
const clone = box.cloneNode(true);
clone.querySelectorAll("button, svg, script, style, [aria-hidden=true]").forEach(e => e.remove());
JSON.stringify({ title: h1.innerText.trim(), url: location.href.split("#")[0], html: clone.innerHTML });
