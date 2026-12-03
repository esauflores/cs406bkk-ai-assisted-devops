// Run on a tutorial or challenge page with a running lab:
//   misu-ai-browser eval --file=verify-done.js
// Returns {done, counter, completeButton, checks, status}.
// done is true when every check passed (status 40), the header counter
// shows N/N, and the item is ready: a tutorial shows the COMPLETE button
// (the user clicks it); a challenge gets status "solved" by itself.
const kind = location.pathname.split("/")[1];          // tutorials | challenges
const name = location.pathname.split("/")[2];
const item = await (await fetch(`/api/${kind}/${name}`)).json();
const playId = item.play && item.play.id;
const tasks = playId ? await (await fetch(`/api/plays/${playId}/tasks`)).json() : [];
const checks = Array.isArray(tasks) ? tasks : [];
const m = document.body.innerText.match(/Tasks\s*(\d+)\s*\/\s*(\d+)/);
const counter = m ? `${m[1]}/${m[2]}` : null;
const completeButton = [...document.querySelectorAll("button")]
  .some(b => /^COMPLETE$/i.test(b.innerText.trim()));
const allPassed = checks.length > 0 && checks.every(t => t.status === 40);
JSON.stringify({
  done: allPassed && !!m && Number(m[1]) === checks.length && Number(m[2]) === checks.length &&
    (completeButton || ["solved", "completed"].includes(item.status)),
  counter,
  completeButton,
  checks: checks.map(t => `${t.name}=${t.status}`),
  playId,
  status: item.status,
});
