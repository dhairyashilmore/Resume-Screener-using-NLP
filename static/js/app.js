/*
 * Resume Screener — frontend
 */

let uploadedFiles = [];
let pasteIndex = 1;
let screeningResults = null;

// ── Tabs ──────────────────────────────────────
function switchTab(tab) {
    document.querySelectorAll('.mode-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
    document.querySelector(`[data-tab="${tab}"]`).classList.add('active');
    document.getElementById(`tab-${tab}`).classList.add('active');
}

// ── Drag & drop ───────────────────────────────
const zone = document.getElementById('uploadZone');

['dragenter', 'dragover'].forEach(e =>
    zone.addEventListener(e, ev => { ev.preventDefault(); zone.classList.add('dragover'); })
);
['dragleave', 'drop'].forEach(e =>
    zone.addEventListener(e, ev => { ev.preventDefault(); zone.classList.remove('dragover'); })
);
zone.addEventListener('drop', e => handleFiles(e.dataTransfer.files));

// ── Files ─────────────────────────────────────
function handleFiles(files) {
    const ok = ['.pdf', '.docx', '.txt', '.doc'];
    for (const f of files) {
        const ext = '.' + f.name.split('.').pop().toLowerCase();
        if (!ok.includes(ext)) { toast(`Skipped ${f.name} — unsupported type`); continue; }
        uploadedFiles.push(f);
    }
    renderFiles();
}

function renderFiles() {
    const el = document.getElementById('fileList');
    el.innerHTML = '';
    uploadedFiles.forEach((f, i) => {
        const ext = f.name.split('.').pop().toUpperCase();
        const size = f.size < 1048576
            ? (f.size / 1024).toFixed(0) + ' KB'
            : (f.size / 1048576).toFixed(1) + ' MB';
        el.innerHTML += `
            <div class="file-item">
                <div class="file-info">
                    <span class="file-ext">${ext}</span>
                    <span class="file-name">${f.name}</span>
                    <span class="file-size">${size}</span>
                </div>
                <button class="file-remove" onclick="removeFile(${i})" title="Remove">×</button>
            </div>`;
    });
}

function removeFile(i) { uploadedFiles.splice(i, 1); renderFiles(); }

// ── Paste entries ─────────────────────────────
function addPasteEntry() {
    const c = document.getElementById('pastedResumes');
    const d = document.createElement('div');
    d.className = 'paste-block';
    d.dataset.index = pasteIndex;
    d.innerHTML = `
        <button class="remove-paste" onclick="this.parentElement.remove()">×</button>
        <input type="text" class="name-input" placeholder="Name (optional)" data-field="name">
        <textarea class="paste-input" placeholder="Paste resume content..." rows="5" data-field="text"></textarea>`;
    c.appendChild(d);
    pasteIndex++;
}

// ── Analyze JD ────────────────────────────────
async function analyzeJD() {
    const jd = document.getElementById('jobDescription').value.trim();
    if (!jd) return toast('Write a job description first');

    const btn = document.getElementById('btnAnalyzeJD');
    btn.textContent = 'Extracting...';
    btn.disabled = true;

    try {
        const res = await fetch('/api/analyze-jd', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ job_description: jd })
        });
        const data = await res.json();
        if (data.success) renderSkills(data.skills, 'jdSkillsPreview');
        else toast(data.error || 'Could not extract skills');
    } catch (e) { toast('Network error'); }

    btn.textContent = 'Extract Skills ↗';
    btn.disabled = false;
}

function renderSkills(skills, id) {
    const el = document.getElementById(id);
    el.classList.remove('hidden');
    let html = '';
    for (const [cat, list] of Object.entries(skills)) {
        html += `<div class="skills-group">
            <div class="skills-group-label">${cat}</div>
            <div class="tag-row">${list.map(s => `<span class="tag tag-default">${s}</span>`).join('')}</div>
        </div>`;
    }
    el.innerHTML = html || '<p style="color:var(--ink-faint);font-size:0.82rem">No specific skills found — try a more detailed description.</p>';
}

// ── Screen ────────────────────────────────────
async function screenResumes() {
    const jd = document.getElementById('jobDescription').value.trim();
    if (!jd) return toast('Add a job description');

    const entries = document.querySelectorAll('.paste-block');
    let hasPaste = false;
    entries.forEach(e => { if (e.querySelector('[data-field="text"]')?.value.trim()) hasPaste = true; });
    if (!uploadedFiles.length && !hasPaste) return toast('Add at least one resume');

    const btn = document.getElementById('btnScreen');
    btn.disabled = true;
    btn.querySelector('.go-label').classList.add('hidden');
    btn.querySelector('.go-loader').classList.remove('hidden');

    const fd = new FormData();
    fd.append('job_description', jd);
    uploadedFiles.forEach(f => fd.append('resumes', f));
    entries.forEach(e => {
        const t = e.querySelector('[data-field="text"]')?.value || '';
        const n = e.querySelector('[data-field="name"]')?.value || '';
        if (t.trim()) { fd.append('pasted_resumes', t); fd.append('pasted_names', n); }
    });

    try {
        const res = await fetch('/api/screen', { method: 'POST', body: fd });
        const data = await res.json();
        if (data.success) {
            screeningResults = data;
            renderResults(data);
            toast(`Done — ${data.total_resumes} resume(s) ranked`);
            setTimeout(() => document.getElementById('resultsSection').scrollIntoView({ behavior: 'smooth' }), 200);
        } else toast(data.error || 'Something went wrong');
    } catch (e) { toast('Network error: ' + e.message); }

    btn.disabled = false;
    btn.querySelector('.go-label').classList.remove('hidden');
    btn.querySelector('.go-loader').classList.add('hidden');
}

// ── Render results ────────────────────────────
function renderResults(data) {
    const sec = document.getElementById('resultsSection');
    sec.classList.remove('hidden');

    document.getElementById('resultsMeta').textContent = `${data.total_resumes} resume(s) · ${data.timestamp}`;

    const r = data.results;
    const avg = (r.reduce((s, x) => s + x.overall_score, 0) / r.length).toFixed(0);
    const top = r.length ? r[0].overall_score : 0;
    const shortlisted = r.filter(x => x.overall_score >= 50).length;

    document.getElementById('summaryCards').innerHTML = `
        <div class="qs-item"><div class="qs-num c-accent">${data.total_resumes}</div><div class="qs-label">Screened</div></div>
        <div class="qs-item"><div class="qs-num c-green">${top}%</div><div class="qs-label">Best Match</div></div>
        <div class="qs-item"><div class="qs-num">${avg}%</div><div class="qs-label">Average</div></div>
        <div class="qs-item"><div class="qs-num c-amber">${shortlisted}</div><div class="qs-label">Shortlisted (≥50%)</div></div>`;

    const c = document.getElementById('resultsContainer');
    c.innerHTML = '';

    r.forEach((x, i) => {
        const sc = x.overall_score >= 65 ? 's-high' : x.overall_score >= 40 ? 's-mid' : 's-low';
        const best = i === 0 && r.length > 1 ? 'best' : '';
        const exp = x.experience_years ? `${x.experience_years}+ yrs exp` : '';
        const edu = x.education?.filter(e => e !== 'Not Detected').join(', ') || '';

        const matched = x.matched_skills.length
            ? x.matched_skills.map(s => `<span class="tag tag-match">${s}</span>`).join('')
            : '<span style="color:var(--ink-faint);font-size:0.78rem">None found</span>';
        const missing = x.missing_skills.length
            ? x.missing_skills.map(s => `<span class="tag tag-miss">${s}</span>`).join('')
            : '<span style="color:var(--green);font-size:0.78rem">All matched ✓</span>';

        c.innerHTML += `
        <div class="cand-card ${best}">
            <div class="cand-top">
                <div class="cand-identity">
                    <div class="cand-rank">${x.rank}</div>
                    <div>
                        <div class="cand-name">${x.candidate_name}</div>
                        <div class="cand-details">
                            ${exp ? `<span class="cand-detail">${exp}</span>` : ''}
                            ${edu ? `<span class="cand-detail">${edu}</span>` : ''}
                        </div>
                    </div>
                </div>
                <div class="cand-score-big">
                    <div class="score-number ${sc}">${x.overall_score}<span class="score-unit">%</span></div>
                    <div class="score-caption">Overall Match</div>
                </div>
            </div>
            <div class="cand-bars">
                <div class="bar-group">
                    <div class="bar-header"><span class="bar-label">Content Similarity</span><span class="bar-val">${x.tfidf_score}%</span></div>
                    <div class="bar-track"><div class="bar-fill bf-blue" data-w="${x.tfidf_score}"></div></div>
                </div>
                <div class="bar-group">
                    <div class="bar-header"><span class="bar-label">Skill Match</span><span class="bar-val">${x.skill_match_score}%</span></div>
                    <div class="bar-track"><div class="bar-fill bf-green" data-w="${x.skill_match_score}"></div></div>
                </div>
            </div>
            <div class="cand-skills">
                <div><div class="skill-sec-label"><span class="ico">✓</span> Matched</div><div class="tag-row">${matched}</div></div>
                <div><div class="skill-sec-label"><span class="ico">✗</span> Missing</div><div class="tag-row">${missing}</div></div>
            </div>
        </div>`;
    });

    // Animate bars
    requestAnimationFrame(() => {
        document.querySelectorAll('.bar-fill[data-w]').forEach(b => {
            b.style.width = b.dataset.w + '%';
        });
    });
}

// ── Export CSV ─────────────────────────────────
function exportResults() {
    if (!screeningResults) return;
    const rows = [['Rank','Name','Overall %','TF-IDF %','Skill Match %','Matched Skills','Missing Skills','Experience','Education']];
    screeningResults.results.forEach(r => {
        rows.push([r.rank, r.candidate_name, r.overall_score, r.tfidf_score, r.skill_match_score,
            '"' + r.matched_skills.join(', ') + '"',
            '"' + r.missing_skills.join(', ') + '"',
            r.experience_years || 'N/A',
            '"' + r.education.join(', ') + '"']);
    });
    const blob = new Blob([rows.map(r => r.join(',')).join('\n')], { type: 'text/csv' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `screening_${new Date().toISOString().slice(0,10)}.csv`;
    a.click();
    URL.revokeObjectURL(a.href);
    toast('CSV downloaded');
}

// ── Toast ─────────────────────────────────────
function toast(msg) {
    document.querySelectorAll('.toast').forEach(t => t.remove());
    const t = document.createElement('div');
    t.className = 'toast';
    t.textContent = msg;
    document.body.appendChild(t);
    setTimeout(() => { t.style.opacity = '0'; t.style.transition = 'opacity 0.3s'; setTimeout(() => t.remove(), 300); }, 3000);
}
