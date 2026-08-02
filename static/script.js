/**
 * script.js — AI Resume Intelligence Platform Frontend Logic
 *
 * Features:
 *   - Multi-resume upload with file accumulation (Recruiter Mode)
 *   - Single resume candidate mode with explanations
 *   - Batch comparison with weighted scoring
 *   - Explainable AI with detailed explanations
 *   - Skill gap analysis & improvement suggestions
 *   - JD insights panel
 *   - Show all skills with Show More/Less toggle
 */

// ============================================================
// State
// ============================================================
var parsedResumes = [];
var selectedFiles = [];
var currentMode = "recruiter"; // "recruiter" or "candidate"
var currentJDText = ""; // Store JD for candidate mode


// ============================================================
// Init
// ============================================================
document.addEventListener("DOMContentLoaded", function () {
    var fileInput = document.getElementById("resume-files");
    var dropArea = document.getElementById("drop-area");

    fileInput.addEventListener("change", function () {
        if (fileInput.files.length > 0) {
            for (var i = 0; i < fileInput.files.length; i++) {
                selectedFiles.push(fileInput.files[i]);
            }
            updateFileList();
        }
    });

    dropArea.addEventListener("dragover", function (e) {
        e.preventDefault();
        e.stopPropagation();
        dropArea.classList.add("drag-over");
    });

    dropArea.addEventListener("dragleave", function (e) {
        e.preventDefault();
        e.stopPropagation();
        dropArea.classList.remove("drag-over");
    });

    dropArea.addEventListener("drop", function (e) {
        e.preventDefault();
        e.stopPropagation();
        dropArea.classList.remove("drag-over");
        if (e.dataTransfer.files.length > 0) {
            for (var i = 0; i < e.dataTransfer.files.length; i++) {
                selectedFiles.push(e.dataTransfer.files[i]);
            }
            updateFileList();
        }
    });
});

function openFilePicker() {
    document.getElementById("resume-files").click();
}

// ============================================================
// File List Display
// ============================================================
function updateFileList() {
    var fileCount = document.getElementById("file-count");
    var fileListDiv = document.getElementById("file-list");
    var listItems = document.getElementById("file-list-items");

    if (selectedFiles.length === 0) {
        fileCount.textContent = "No files selected";
        fileCount.style.color = "";
        fileListDiv.style.display = "none";
        return;
    }

    fileCount.textContent = selectedFiles.length + " file" + (selectedFiles.length > 1 ? "s" : "") + " selected";
    fileCount.style.color = "#b4b0ff";

    listItems.innerHTML = "";
    for (var i = 0; i < selectedFiles.length; i++) {
        var li = document.createElement("li");
        var nameSpan = document.createElement("span");
        nameSpan.textContent = selectedFiles[i].name;

        var removeBtn = document.createElement("button");
        removeBtn.textContent = "✕";
        removeBtn.className = "file-remove-btn";
        removeBtn.setAttribute("data-index", i);
        removeBtn.onclick = function () {
            var idx = parseInt(this.getAttribute("data-index"));
            selectedFiles.splice(idx, 1);
            updateFileList();
        };

        li.appendChild(nameSpan);
        li.appendChild(removeBtn);
        listItems.appendChild(li);
    }
    fileListDiv.style.display = "block";
}

function clearFiles() {
    selectedFiles = [];
    document.getElementById("resume-files").value = "";
    updateFileList();
}

// ============================================================
// Upload Multiple Resumes
// ============================================================
async function uploadResumes() {
    if (selectedFiles.length === 0) {
        showToast("Please select one or more resume files.", "error");
        return;
    }

    var formData = new FormData();
    for (var i = 0; i < selectedFiles.length; i++) {
        formData.append("resumes", selectedFiles[i]);
    }

    showLoading("Parsing " + selectedFiles.length + " resume(s)...");

    try {
        var response = await fetch("/upload", { method: "POST", body: formData });
        var data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Upload failed.");
        }

        parsedResumes = data.resumes;

        if (data.errors && data.errors.length > 0) {
            data.errors.forEach(function (err) { showToast(err, "error"); });
        }

        displayParsedResumes(parsedResumes);
        showToast(parsedResumes.length + " resume(s) parsed successfully!", "success");
    } catch (error) {
        showToast(error.message, "error");
    } finally {
        hideLoading();
    }
}

// ============================================================
// Display Parsed Resumes (Show ALL skills)
// ============================================================
function displayParsedResumes(resumes) {
    var container = document.getElementById("parsed-list");
    container.innerHTML = "";
    document.getElementById("parsed-count").textContent = resumes.length;

    resumes.forEach(function (r, idx) {
        var card = document.createElement("div");
        card.className = "parsed-mini-card";

        var skillsHtml = buildSkillTags(r.skills, "parsed-skills-" + idx);

        card.innerHTML =
            '<div class="mini-card-top">' +
            '<strong>' + esc(r.name) + '</strong>' +
            '<span class="mini-email">' + esc(r.email) + '</span>' +
            '</div>' +
            '<div class="skill-tags-wrap" id="parsed-skills-wrap-' + idx + '">' +
            skillsHtml +
            '</div>';

        container.appendChild(card);
    });

    document.getElementById("parsed-result").style.display = "block";
}

/**
 * Build skill tags HTML with Show More/Less toggle.
 * Shows first 8 skills, rest hidden behind toggle.
 */
function buildSkillTags(skills, id) {
    if (!skills || skills.length === 0) return '<span class="no-skills">No skills detected</span>';

    var VISIBLE = 8;
    var html = '<div class="skill-tags">';

    for (var i = 0; i < skills.length; i++) {
        var hiddenClass = i >= VISIBLE ? ' skill-hidden' : '';
        html += '<span class="skill-tag' + hiddenClass + '" data-group="' + id + '">' + esc(skills[i]) + '</span>';
    }

    html += '</div>';

    if (skills.length > VISIBLE) {
        html += '<button class="show-more-btn" onclick="toggleSkills(\'' + id + '\', this)">' +
            'Show ' + (skills.length - VISIBLE) + ' more</button>';
    }

    return html;
}

function toggleSkills(groupId, btn) {
    var tags = document.querySelectorAll('[data-group="' + groupId + '"].skill-hidden');
    var expanded = btn.getAttribute("data-expanded") === "true";

    tags.forEach(function (tag) {
        tag.style.display = expanded ? "none" : "inline-block";
    });

    if (expanded) {
        var count = tags.length;
        btn.textContent = "Show " + count + " more";
        btn.setAttribute("data-expanded", "false");
    } else {
        btn.textContent = "Show less";
        btn.setAttribute("data-expanded", "true");
    }
}

// ============================================================
// Analyze All — Batch Compare with Weighted Scoring
// ============================================================
async function analyzeAll() {
    var jdText = document.getElementById("jd-text").value.trim();

    if (!jdText) {
        showToast("Please paste a job description first (Step 1).", "error");
        return;
    }
    if (parsedResumes.length === 0) {
        showToast("Please upload and parse resumes first (Step 2).", "error");
        return;
    }

    showLoading("Analyzing " + parsedResumes.length + " resume(s) with weighted scoring...");

    try {
        var response = await fetch("/analyze-all", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ resumes: parsedResumes, jd_text: jdText }),
        });

        var data = await response.json();
        if (!response.ok) throw new Error(data.error || "Analysis failed.");

        // Show duplicate badge if duplicates were removed
        if (data.duplicates_removed && data.duplicates_removed > 0) {
            showDuplicateBadge(data.duplicates_removed);
        } else {
            hideDuplicateBadge();
        }

        renderSummary(data.summary);
        renderRankingTable(data.results);
        renderCandidateCards(data.results);

        var msg = "Analysis complete! " + data.results.length + " candidates ranked.";
        if (data.duplicates_removed > 0) {
            msg += " (" + data.duplicates_removed + " duplicate(s) resolved)";
        }
        showToast(msg, "success");
    } catch (error) {
        showToast(error.message, "error");
    } finally {
        hideLoading();
    }
}

// ============================================================
// Render Summary Stats
// ============================================================
function renderSummary(summary) {
    document.getElementById("stat-total").textContent = summary.total_candidates;
    document.getElementById("stat-avg").textContent = summary.avg_score + "%";
    document.getElementById("stat-top").textContent = summary.top_candidate;
    document.getElementById("summary-section").style.display = "block";
    document.getElementById("summary-section").scrollIntoView({ behavior: "smooth", block: "start" });
}

// ============================================================
// Render Ranking Table (with new columns)
// ============================================================
function renderRankingTable(results) {
    var tbody = document.getElementById("ranking-body");
    tbody.innerHTML = "";

    results.forEach(function (r, index) {
        var rank = index + 1;
        var tr = document.createElement("tr");

        if (rank <= 3) tr.className = "row-top";
        else if (r.score < 50) tr.className = "row-low";

        var rankClass = rank === 1 ? "rank-1" : rank === 2 ? "rank-2" : rank === 3 ? "rank-3" : "rank-default";
        var scoreClass = r.score >= 70 ? "score-high" : r.score >= 50 ? "score-mid" : "score-low";

        var skillCount = r.skills ? r.skills.length : 0;

        tr.innerHTML =
            '<td><span class="rank-badge ' + rankClass + '">' + rank + '</span></td>' +
            '<td><strong>' + esc(r.name) + '</strong></td>' +
            '<td><span class="score-badge ' + scoreClass + '">' + r.score + '%</span></td>' +
            '<td>' + (r.semantic_score || 0) + '%</td>' +
            '<td>' + (r.project_relevance || 0) + '%</td>' +
            '<td>' + (r.impact_detected ? '<span class="impact-yes">✔ Yes</span>' : '<span class="impact-no">✘ No</span>') + '</td>' +
            '<td>' + skillCount + '</td>';

        tbody.appendChild(tr);
    });

    document.getElementById("ranking-section").style.display = "block";
}

// ============================================================
// Render Candidate Detail Cards (all skills + new metrics)
// ============================================================
function renderCandidateCards(results) {
    var container = document.getElementById("candidate-cards");
    container.innerHTML = "";

    results.forEach(function (r, index) {
        var rank = index + 1;
        var scoreColor = r.score >= 70 ? "#22c55e" : r.score >= 50 ? "#eab308" : "#ef4444";

        // All skills with show more
        var allSkillsHtml = buildSkillTags(r.skills, "card-skills-" + index);

        // Matching skills
        var matchHtml = "";
        if (r.skill_gap && r.skill_gap.matching.length > 0) {
            r.skill_gap.matching.forEach(function (s) {
                matchHtml += '<li class="gap-match">✔ ' + esc(s) + '</li>';
            });
        } else {
            matchHtml = '<li class="gap-none">No matching skills</li>';
        }

        // Missing skills
        var missHtml = "";
        if (r.skill_gap && r.skill_gap.missing.length > 0) {
            r.skill_gap.missing.forEach(function (s) {
                missHtml += '<li class="gap-miss">✘ ' + esc(s) + '</li>';
            });
        } else {
            missHtml = '<li class="gap-none">No missing skills — great match!</li>';
        }

        // --- NEW: Skill Depth Analysis ---
        var skillDepthHtml = "";
        if (r.skill_depth && r.skill_depth.analysis && r.skill_depth.analysis.length > 0) {
            r.skill_depth.analysis.forEach(function (sd) {
                var depthColor = sd.depth === "HIGH" ? "#22c55e" : sd.depth === "MEDIUM" ? "#eab308" : "#ef4444";
                skillDepthHtml += '<div class="skill-depth-item">' +
                    '<span class="skill-name">' + esc(sd.skill) + '</span>' +
                    '<span class="depth-badge" style="background-color:' + depthColor + '">' + sd.depth + '</span>' +
                    '</div>';
            });
        }

        // --- NEW: Project Impact ---
        var projectImpactHtml = "";
        if (r.project_impact) {
            var impactLevel = r.project_impact.overall_impact >= 0.6 ? "HIGH" : r.project_impact.overall_impact >= 0.35 ? "MEDIUM" : "LOW";
            var impactColor = impactLevel === "HIGH" ? "#22c55e" : impactLevel === "MEDIUM" ? "#eab308" : "#ef4444";
            projectImpactHtml = '<div class="project-impact-box">' +
                '<span>Impact Score: ' + (r.project_impact.overall_impact * 100).toFixed(0) + '%</span>' +
                '<span class="depth-badge" style="background-color:' + impactColor + '">' + impactLevel + '</span>' +
                '<span style="font-size:12px; color:#999;">High Impact: ' + r.project_impact.high_impact_count + '</span>' +
                '</div>';
        }

        // --- NEW: Role Fit Prediction ---
        var roleFitHtml = "";
        if (r.role_fit) {
            var confLevel = Math.round(r.role_fit.confidence * 100);
            roleFitHtml = '<div class="role-fit-box">' +
                '<strong>Predicted Role:</strong> ' + esc(r.role_fit.best_role) + ' (' + confLevel + '%)' +
                '</div>';
        }

        // --- NEW: Hiring Risk ---
        var riskHtml = "";
        if (r.hiring_risk) {
            var riskColor = r.hiring_risk.risk_level === "HIGH" ? "#ef4444" : r.hiring_risk.risk_level === "MEDIUM" ? "#eab308" : "#22c55e";
            riskHtml = '<div class="hiring-risk-box">' +
                '<strong>Hiring Risk:</strong> ' +
                '<span class="risk-badge" style="background-color:' + riskColor + '">' + r.hiring_risk.risk_level + '</span>' +
                '</div>';
        }

        var card = document.createElement("div");
        card.className = "candidate-card" + (rank <= 3 ? " top-candidate" : "");

        card.innerHTML =
            '<div class="cand-header">' +
            '<div class="cand-rank"><span class="rank-badge ' +
            (rank === 1 ? 'rank-1' : rank === 2 ? 'rank-2' : rank === 3 ? 'rank-3' : 'rank-default') +
            '">' + rank + '</span></div>' +
            '<div class="cand-info">' +
            '<h3>' + esc(r.name) + '</h3>' +
            '<p>' + esc(r.email) + '</p>' +
            '</div>' +
            '<div class="cand-score" style="color:' + scoreColor + '">' +
            r.score + '%' +
            '</div>' +
            '</div>' +

            // Metrics row
            '<div class="cand-metrics">' +
            '<div class="metric"><span class="metric-val">' + (r.skills ? r.skills.length : 0) + '</span><span class="metric-lbl">Total Skills</span></div>' +
            '<div class="metric"><span class="metric-val">' + (r.semantic_score || 0) + '%</span><span class="metric-lbl">Semantic</span></div>' +
            '<div class="metric"><span class="metric-val">' + (r.project_relevance || 0) + '%</span><span class="metric-lbl">Project Rel.</span></div>' +
            '<div class="metric"><span class="metric-val">' + (r.impact_detected ? '✔ Yes' : '✘ No') + '</span><span class="metric-lbl">Impact</span></div>' +
            (r.impact_bonus ? '<div class="metric"><span class="metric-val bonus">+' + r.impact_bonus + '%</span><span class="metric-lbl">Impact Bonus</span></div>' : '') +
            '</div>' +

            // NEW: Intelligence Features Section
            (skillDepthHtml || projectImpactHtml || roleFitHtml || riskHtml ? 
            '<div class="intelligence-section">' +
            '<h4>🧠 Advanced Intelligence</h4>' +
            (skillDepthHtml ? '<div class="skill-depth-section"><h5>Skill Depth Analysis</h5><div class="skill-depth-list">' + skillDepthHtml + '</div></div>' : '') +
            (projectImpactHtml ? '<div class="project-impact-section"><h5>Project Impact</h5>' + projectImpactHtml + '</div>' : '') +
            (roleFitHtml ? '<div class="role-fit-section"><h5>Role Fit Prediction</h5>' + roleFitHtml + '</div>' : '') +
            (riskHtml ? '<div class="hiring-risk-section"><h5>Hiring Assessment</h5>' + riskHtml + '</div>' : '') +
            '</div>'
            : '') +

            // All skills
            '<div class="cand-skills">' +
            '<h4>All Skills</h4>' +
            allSkillsHtml +
            '</div>' +

            // Skill gap
            '<div class="cand-gap">' +
            '<div class="gap-col">' +
            '<h4>✅ Matching Skills</h4>' +
            '<ul>' + matchHtml + '</ul>' +
            '</div>' +
            '<div class="gap-col">' +
            '<h4>❌ Missing Skills</h4>' +
            '<ul>' + missHtml + '</ul>' +
            '</div>' +
            '</div>';

        container.appendChild(card);
    });

    document.getElementById("detail-section").style.display = "block";
}

// ============================================================
// NEW: Mode Switching (Recruiter vs Candidate)
// ============================================================
function switchMode(mode) {
    currentMode = mode;

    var recruiterContent = document.getElementById("recruiter-mode-content");
    var candidateContent = document.getElementById("candidate-mode-content");
    var recruiterBtn = document.getElementById("recruiter-mode-btn");
    var candidateBtn = document.getElementById("candidate-mode-btn");

    if (mode === "recruiter") {
        recruiterContent.style.display = "block";
        candidateContent.style.display = "none";
        recruiterBtn.classList.add("mode-btn-active");
        candidateBtn.classList.remove("mode-btn-active");
    } else {
        recruiterContent.style.display = "none";
        candidateContent.style.display = "block";
        recruiterBtn.classList.remove("mode-btn-active");
        candidateBtn.classList.add("mode-btn-active");
    }
}

// ============================================================
// NEW: JD Insights Panel (OnBlur of JD textarea)
// ============================================================
function loadJDInsights() {
    var jdText = document.getElementById("jd-text").value.trim();

    if (!jdText || jdText.length < 50) {
        document.getElementById("jd-insights-panel").style.display = "none";
        return;
    }

    fetch("/jd-insights", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ jd_text: jdText }),
    })
        .then(function (res) { return res.json(); })
        .then(function (data) {
            if (data.error) return;
            displayJDInsights(data);
        })
        .catch(function (err) { console.error("JD insights error:", err); });
}

function displayJDInsights(data) {
    var panel = document.getElementById("jd-insights-panel");
    var content = document.getElementById("jd-insights-content");

    var html = "";
    html += '<p><strong>Role Type:</strong> ' + esc(data.role_type || "Software Engineer") + '</p>';
    html += '<p><strong>Seniority:</strong> ' + esc(data.seniority_level || "Unknown") + '</p>';

    if (data.top_skills && data.top_skills.length > 0) {
        html += '<p><strong>Top Skills:</strong><br>';
        for (var i = 0; i < Math.min(5, data.top_skills.length); i++) {
            html += '<span class="skill-tag">' + esc(data.top_skills[i]) + '</span> ';
        }
        html += '</p>';
    }

    content.innerHTML = html;
    panel.style.display = "block";
}

// ============================================================
// NEW: Candidate Mode - File Handling
// ============================================================
function openCandidateFilePicker() {
    document.getElementById("candidate-resume-file").click();
}

document.addEventListener("DOMContentLoaded", function () {
    // Setup candidate mode file input
    var candidateFile = document.getElementById("candidate-resume-file");
    if (candidateFile) {
        candidateFile.addEventListener("change", function () {
            if (this.files.length > 0) {
                document.getElementById("candidate-file-count").textContent = this.files[0].name;
                document.getElementById("candidate-file-count").style.color = "#b4b0ff";
            }
        });
    }

    // Setup candidate mode drag-drop
    var candidateDropArea = document.getElementById("candidate-drop-area");
    if (candidateDropArea) {
        candidateDropArea.addEventListener("dragover", function (e) {
            e.preventDefault();
            e.stopPropagation();
            this.classList.add("drag-over");
        });

        candidateDropArea.addEventListener("dragleave", function (e) {
            e.preventDefault();
            e.stopPropagation();
            this.classList.remove("drag-over");
        });

        candidateDropArea.addEventListener("drop", function (e) {
            e.preventDefault();
            e.stopPropagation();
            this.classList.remove("drag-over");
            if (e.dataTransfer.files.length > 0) {
                var file = e.dataTransfer.files[0];
                document.getElementById("candidate-resume-file").files = e.dataTransfer.files;
                document.getElementById("candidate-file-count").textContent = file.name;
                document.getElementById("candidate-file-count").style.color = "#b4b0ff";
            }
        });
    }

    // JD insights on blur in recruiter mode
    var jdText = document.getElementById("jd-text");
    if (jdText) {
        jdText.addEventListener("blur", loadJDInsights);
    }
});

// ============================================================
// NEW: Candidate Analyze Function
// ============================================================
async function candidateAnalyze() {
    var jdText = document.getElementById("candidate-jd-text").value.trim();
    var resumeFile = document.getElementById("candidate-resume-file");

    if (!jdText) {
        showToast("Please paste a job description.", "error");
        return;
    }

    if (!resumeFile || !resumeFile.files || resumeFile.files.length === 0) {
        showToast("Please upload your resume.", "error");
        return;
    }

    showLoading("Analyzing your resume...");

    try {
        // Step 1: Parse resume
        var formData = new FormData();
        formData.append("resumes", resumeFile.files[0]);

        var uploadRes = await fetch("/upload", { method: "POST", body: formData });
        var uploadData = await uploadRes.json();

        if (!uploadRes.ok || !uploadData.resumes || uploadData.resumes.length === 0) {
            throw new Error("Could not parse your resume. Please check the file format.");
        }

        var parsedResume = uploadData.resumes[0];

        // Step 2: Analyze against JD
        var analyzeRes = await fetch("/candidate-analyze", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                resume_text: parsedResume.raw_text,
                jd_text: jdText,
                name: parsedResume.name || "You",
                email: parsedResume.email || "Not provided",
                skills: parsedResume.skills || [],
            }),
        });

        var analyzeData = await analyzeRes.json();

        if (!analyzeRes.ok) {
            throw new Error(analyzeData.error || "Analysis failed.");
        }

        // Display results
        displayCandidateResults(analyzeData);
        showToast("Analysis complete!", "success");
    } catch (error) {
        showToast(error.message, "error");
    } finally {
        hideLoading();
    }
}

function displayCandidateResults(data) {
    var resultSection = document.getElementById("candidate-result-section");
    var scoreCard = document.getElementById("candidate-score-card");

    // Score card with breakdown
    var scoreColor = data.score >= 70 ? "#22c55e" : data.score >= 50 ? "#eab308" : "#ef4444";
    var decisionLabel = data.explanation.decision;
    var decisionColor = data.explanation.decision_color;

    var scoreHtml = '';
    scoreHtml += '<div class="score-display">';
    scoreHtml += '<div style="font-size:3em; font-weight:bold; color:' + scoreColor + ';">' + Math.round(data.score) + '%</div>';
    scoreHtml += '<div style="color:' + decisionColor + '; font-weight:bold; font-size:1.2em; margin-top:10px;">' + decisionLabel + '</div>';
    scoreHtml += '</div>';

    // Score breakdown visualization
    scoreHtml += '<div class="score-breakdown" style="margin-top:20px;">';
    scoreHtml += '<div class="breakdown-item">';
    scoreHtml += '<span class="breakdown-label">Semantic Match</span>';
    scoreHtml += '<div class="breakdown-bar"><div class="breakdown-fill" style="width:' + data.semantic_score + '%; background:#3b82f6;"></div></div>';
    scoreHtml += '<span class="breakdown-value">' + data.semantic_score.toFixed(0) + '%</span>';
    scoreHtml += '</div>';

    scoreHtml += '<div class="breakdown-item">';
    scoreHtml += '<span class="breakdown-label">Skill Match</span>';
    scoreHtml += '<div class="breakdown-bar"><div class="breakdown-fill" style="width:' + data.skill_ratio + '%; background:#8b5cf6;"></div></div>';
    scoreHtml += '<span class="breakdown-value">' + data.skill_ratio.toFixed(0) + '%</span>';
    scoreHtml += '</div>';

    scoreHtml += '<div class="breakdown-item">';
    scoreHtml += '<span class="breakdown-label">Project Relevance</span>';
    scoreHtml += '<div class="breakdown-bar"><div class="breakdown-fill" style="width:' + data.project_relevance + '%; background:#ec4899;"></div></div>';
    scoreHtml += '<span class="breakdown-value">' + data.project_relevance.toFixed(0) + '%</span>';
    scoreHtml += '</div>';

    if (data.impact_bonus > 0) {
        scoreHtml += '<div class="breakdown-item">';
        scoreHtml += '<span class="breakdown-label">Impact Bonus</span>';
        scoreHtml += '<div class="breakdown-bar"><div class="breakdown-fill" style="width:' + Math.min(100, data.impact_bonus * 20) + '%; background:#10b981;"></div></div>';
        scoreHtml += '<span class="breakdown-value">+' + data.impact_bonus.toFixed(1) + '%</span>';
        scoreHtml += '</div>';
    }

    scoreHtml += '</div>';

    // --- NEW: Advanced Intelligence Summary ---
    scoreHtml += '<div class="intelligence-summary" style="margin-top:30px; padding-top:20px; border-top:2px solid #e5e7eb;">';
    scoreHtml += '<h3 style="color:#1f2937; margin-bottom:15px;">🧠 Advanced Intelligence Analysis</h3>';
    
    // Skill Depth
    if (data.skill_depth && data.skill_depth.analysis && data.skill_depth.analysis.length > 0) {
        scoreHtml += '<div style="margin-bottom:20px;">';
        scoreHtml += '<h4 style="color:#6366f1; margin-bottom:10px;">Skill Depth Levels</h4>';
        scoreHtml += '<div style="display: flex; flex-wrap: wrap; gap: 10px;">';
        data.skill_depth.analysis.forEach(function (sd) {
            var depthColor = sd.depth === "HIGH" ? "#22c55e" : sd.depth === "MEDIUM" ? "#eab308" : "#ef4444";
            scoreHtml += '<div style="background:#f3f4f6; padding:8px 12px; border-radius:6px; display:flex; align-items:center; gap:8px;">' +
                '<span style="font-weight:500;">' + esc(sd.skill) + '</span>' +
                '<span style="background:' + depthColor + '; color:white; padding:2px 8px; border-radius:4px; font-size:11px; font-weight:bold;">' + sd.depth + '</span>' +
                '</div>';
        });
        scoreHtml += '</div>';
        scoreHtml += '</div>';
    }

    // Project Impact
    if (data.project_impact) {
        var impactLevel = data.project_impact.overall_impact >= 0.6 ? "HIGH" : data.project_impact.overall_impact >= 0.35 ? "MEDIUM" : "LOW";
        var impactColor = impactLevel === "HIGH" ? "#22c55e" : impactLevel === "MEDIUM" ? "#eab308" : "#ef4444";
        scoreHtml += '<div style="margin-bottom:20px;">';
        scoreHtml += '<h4 style="color:#6366f1; margin-bottom:10px;">Project Impact Assessment</h4>';
        scoreHtml += '<div style="display:flex; align-items:center; gap:15px;">';
        scoreHtml += '<div>';
        scoreHtml += '<span style="font-size:18px; font-weight:bold; color:' + impactColor + ';">' + (data.project_impact.overall_impact * 100).toFixed(0) + '%</span><br/>';
        scoreHtml += '<span style="font-size:12px; color:#6b7280;">Overall Impact</span>';
        scoreHtml += '</div>';
        scoreHtml += '<div>';
        scoreHtml += '<span style="background:' + impactColor + '; color:white; padding:4px 12px; border-radius:6px; font-weight:bold; font-size:13px;">' + impactLevel + '</span>';
        scoreHtml += '</div>';
        scoreHtml += '<div style="font-size:12px; color:#6b7280;">';
        scoreHtml += 'High Impact Projects: <strong>' + data.project_impact.high_impact_count + '</strong>';
        scoreHtml += '</div>';
        scoreHtml += '</div>';
        scoreHtml += '</div>';
    }

    // Role Fit
    if (data.role_fit) {
        var confScore = Math.round(data.role_fit.confidence * 100);
        scoreHtml += '<div style="margin-bottom:20px;">';
        scoreHtml += '<h4 style="color:#6366f1; margin-bottom:10px;">Best-Fit Role Prediction</h4>';
        scoreHtml += '<div style="background:#f0f9ff; padding:12px; border-left:4px solid #0284c7; border-radius:4px;">';
        scoreHtml += '<div style="font-weight:bold; font-size:1.1em; color:#0c4a6e;">' + esc(data.role_fit.best_role) + '</div>';
        scoreHtml += '<div style="margin-top:5px; font-size:12px; color:#0c4a6e;">Confidence: <strong>' + confScore + '%</strong></div>';
        if (data.role_fit.secondary_roles && data.role_fit.secondary_roles.length > 0) {
            scoreHtml += '<div style="margin-top:8px; font-size:12px; color:#0c4a6e;">Secondary: ' + esc(data.role_fit.secondary_roles.slice(0, 2).join(', ')) + '</div>';
        }
        scoreHtml += '</div>';
        scoreHtml += '</div>';
    }

    // Hiring Risk
    if (data.hiring_risk) {
        var riskColor = data.hiring_risk.risk_level === "HIGH" ? "#ef4444" : data.hiring_risk.risk_level === "MEDIUM" ? "#eab308" : "#22c55e";
        var riskBgColor = data.hiring_risk.risk_level === "HIGH" ? "#fef2f2" : data.hiring_risk.risk_level === "MEDIUM" ? "#fefce8" : "#f0fdf4";
        scoreHtml += '<div style="margin-bottom:20px;">';
        scoreHtml += '<h4 style="color:#6366f1; margin-bottom:10px;">Hiring Risk Assessment</h4>';
        scoreHtml += '<div style="background:' + riskBgColor + '; padding:12px; border-left:4px solid ' + riskColor + '; border-radius:4px;">';
        scoreHtml += '<div style="display:flex; align-items:center; gap:10px; margin-bottom:8px;">';
        scoreHtml += '<span style="font-weight:bold; color:' + riskColor + ';">Risk Level: </span>';
        scoreHtml += '<span style="background:' + riskColor + '; color:white; padding:2px 8px; border-radius:4px; font-weight:bold; font-size:12px;">' + data.hiring_risk.risk_level + '</span>';
        scoreHtml += '</div>';
        if (data.hiring_risk.critical_issues && data.hiring_risk.critical_issues.length > 0) {
            scoreHtml += '<div style="font-size:12px; color:#6b7280;"><strong>Critical Issues:</strong> ' + esc(data.hiring_risk.critical_issues.slice(0, 2).join(', ')) + '</div>';
        }
        scoreHtml += '</div>';
        scoreHtml += '</div>';
    }

    scoreHtml += '</div>';

    scoreCard.innerHTML = scoreHtml;

    // Display explanation
    if (data.explanation) {
        var expBox = document.getElementById("candidate-explanation-box");
        displayExplanation(data.explanation);
        expBox.style.display = "block";
    }

    // Display fit report
    if (data.fit_report) {
        var fitBox = document.getElementById("candidate-fit-report");
        displayFitReport(data.fit_report);
        fitBox.style.display = "block";
    }

    // Display suggestions
    if (data.suggestions && data.suggestions.length > 0) {
        var sugBox = document.getElementById("candidate-suggestions-box");
        displaySuggestions(data.suggestions);
        sugBox.style.display = "block";
    }

    resultSection.style.display = "block";
    resultSection.scrollIntoView({ behavior: "smooth", block: "start" });
}

function displayExplanation(explanation) {
    var content = document.getElementById("candidate-explanation-content");

    var html = '';
    html += '<p style="font-size:1.1em; margin-bottom:15px;"><strong>' + esc(explanation.summary) + '</strong></p>';

    html += '<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-top:15px;">';

    // Strengths
    html += '<div class="explanation-box">';
    html += '<h4 style="color:#22c55e; margin-bottom:10px;">✅ Strengths</h4>';
    html += '<ul style="list-style: none; padding: 0;">';
    if (explanation.strengths && explanation.strengths.length > 0) {
        explanation.strengths.forEach(function (s) {
            html += '<li style="margin-bottom:8px; padding-left:0;">' + esc(s) + '</li>';
        });
    }
    html += '</ul>';
    html += '</div>';

    // Weaknesses
    html += '<div class="explanation-box">';
    html += '<h4 style="color:#ef4444; margin-bottom:10px;">❌ Areas for Improvement</h4>';
    html += '<ul style="list-style: none; padding: 0;">';
    if (explanation.weaknesses && explanation.weaknesses.length > 0) {
        explanation.weaknesses.forEach(function (w) {
            html += '<li style="margin-bottom:8px; padding-left:0;">' + esc(w) + '</li>';
        });
    }
    html += '</ul>';
    html += '</div>';

    html += '</div>';

    // Key insights
    if (explanation.key_insights && explanation.key_insights.length > 0) {
        html += '<div style="margin-top:15px; padding:15px; background:#f0f9ff; border-radius:8px;">';
        html += '<h4>💡 Key Insights</h4>';
        html += '<ul style="list-style:none; padding:0;  margin:0;">';
        explanation.key_insights.forEach(function (insight) {
            html += '<li style="margin-bottom:8px;">' + esc(insight) + '</li>';
        });
        html += '</ul>';
        html += '</div>';
    }

    content.innerHTML = html;
}

function displayFitReport(report) {
    var content = document.getElementById("candidate-fit-content");

    var html = '';
    html += '<p><strong>Match Score:</strong> ' + Math.round(report.match_score) + '%</p>';

    html += '<div style="display: grid; grid-template-columns: 1fr 1fr; gap:20px; margin-top:15px;">';

    // Strengths in fit report
    html += '<div>';
    html += '<h4>Strengths</h4>';
    html += '<ul style="list-style: none; padding:0;">';
    if (report.strengths_detailed && report.strengths_detailed.length > 0) {
        report.strengths_detailed.forEach(function (s) {
            html += '<li style="margin-bottom:8px;"><strong>✓</strong> ' + esc(s) + '</li>';
        });
    }
    html += '</ul>';
    html += '</div>';

    // Weaknesses in fit report
    html += '<div>';
    html += '<h4>Areas for Improvement</h4>';
    html += '<ul style="list-style: none; padding:0;">';
    if (report.weaknesses_detailed && report.weaknesses_detailed.length > 0) {
        report.weaknesses_detailed.forEach(function (w) {
            html += '<li style="margin-bottom:8px;"><strong>✗</strong> ' + esc(w) + '</li>';
        });
    }
    html += '</ul>';
    html += '</div>';

    html += '</div>';

    content.innerHTML = html;
}

function displaySuggestions(suggestions) {
    var content = document.getElementById("candidate-suggestions-content");

    var html = '';

    if (!suggestions || suggestions.length === 0) {
        html = '<p>No suggestions at this time. You\'re a great fit!</p>';
    } else {
        suggestions.forEach(function (sugg, idx) {
            var priorityColor = sugg.priority === "high" ? "#ef4444" : sugg.priority === "medium" ? "#f59e0b" : "#6b7280";
            var priorityLabel = sugg.priority.charAt(0).toUpperCase() + sugg.priority.slice(1);

            html += '<div style="margin-bottom:15px; padding:12px; border-left:4px solid ' + priorityColor + '; background:#f9fafb; border-radius:4px;">';
            html += '<div style="display:flex; justify-content:space-between;">';
            html += '<strong>' + esc(sugg.title) + '</strong>';
            html += '<span style="font-size:0.85em; color:' + priorityColor + '; font-weight:bold;">' + priorityLabel + '</span>';
            html += '</div>';
            html += '<p style="margin:8px 0 0 0; font-size:0.95em; color:#4b5563;">' + esc(sugg.description) + '</p>';
            html += '</div>';
        });
    }

    content.innerHTML = html;
}

// ============================================================
// Load Candidates from DB
// ============================================================
async function loadCandidates() {
    try {
        var response = await fetch("/candidates");
        var candidates = await response.json();
        if (!candidates || candidates.length === 0) return;

        var tbody = document.getElementById("ranking-body");
        tbody.innerHTML = "";

        candidates.forEach(function (c, index) {
            var rank = index + 1;
            var tr = document.createElement("tr");
            if (rank <= 3) tr.className = "row-top";
            else if (c.score < 50) tr.className = "row-low";

            var rankClass = rank === 1 ? "rank-1" : rank === 2 ? "rank-2" : rank === 3 ? "rank-3" : "rank-default";
            var scoreClass = c.score >= 70 ? "score-high" : c.score >= 50 ? "score-mid" : "score-low";

            tr.innerHTML =
                '<td><span class="rank-badge ' + rankClass + '">' + rank + '</span></td>' +
                '<td><strong>' + esc(c.name) + '</strong></td>' +
                '<td><span class="score-badge ' + scoreClass + '">' + c.score + '%</span></td>' +
                '<td>' + (c.similarity_score || 0) + '%</td>' +
                '<td>' + (c.project_relevance || 0) + '%</td>' +
                '<td>' + (c.impact_detected ? '<span class="impact-yes">✔ Yes</span>' : '<span class="impact-no">✘ No</span>') + '</td>' +
                '<td>' + (c.skill_count || 0) + '</td>';

            tbody.appendChild(tr);
        });

        document.getElementById("ranking-section").style.display = "block";
    } catch (error) {
        console.error("Failed to load candidates:", error);
    }
}

// ============================================================
// CSV Download
// ============================================================
function downloadCSV() {
    window.location.href = "/download-csv";
    showToast("Download started!", "success");
}

// ============================================================
// Utilities
// ============================================================

function showLoading(message) {
    document.getElementById("loading-text").textContent = message || "Processing...";
    document.getElementById("loading-overlay").classList.add("active");
}

function hideLoading() {
    document.getElementById("loading-overlay").classList.remove("active");
}

function showToast(message, type) {
    var toast = document.getElementById("toast");
    toast.textContent = message;
    toast.className = "toast " + (type || "success") + " show";
    setTimeout(function () { toast.classList.remove("show"); }, 3500);
}

function esc(text) {
    if (!text) return "";
    var div = document.createElement("div");
    div.appendChild(document.createTextNode(text));
    return div.innerHTML;
}

// ============================================================
// Duplicate Badge
// ============================================================
function showDuplicateBadge(count) {
    hideDuplicateBadge(); // remove any existing badge
    var badge = document.createElement("div");
    badge.id = "dedup-badge";
    badge.className = "dedup-badge";
    badge.innerHTML = '⚠️ <strong>' + count + ' duplicate email(s) detected</strong> — best version selected for each.';
    var summary = document.getElementById("summary-section");
    summary.parentNode.insertBefore(badge, summary);
}

function hideDuplicateBadge() {
    var existing = document.getElementById("dedup-badge");
    if (existing) existing.remove();
}

// ============================================================
// NEW: EMAIL & FEEDBACK SYSTEM
// ============================================================

/**
 * Load default email template from server.
 */
async function loadDefaultTemplate() {
    try {
        var response = await fetch("/get-template");
        var data = await response.json();
        
        if (data.template) {
            document.getElementById("email-template").value = data.template;
            if (data.is_default) {
                showToast("Default template loaded", "success");
            } else {
                showToast("Existing template loaded", "success");
            }
        }
    } catch (error) {
        showToast("Failed to load template: " + error.message, "error");
    }
}

/**
 * Preview template with sample candidate data.
 */
function previewTemplate() {
    var template = document.getElementById("email-template").value.trim();
    
    if (!template) {
        showToast("Email template is empty", "error");
        return;
    }
    
    // Validate template has required placeholders
    if (!template.includes("{{candidate_name}}") || !template.includes("{{report_link}}")) {
        showToast("Template must include {{candidate_name}} and {{report_link}}", "error");
        return;
    }
    
    // Render sample
    var sampleEmail = template
        .replace("{{candidate_name}}", "John Smith")
        .replace("{{report_link}}", "http://localhost:5000/report/123");
    
    // Show modal preview
    var previewHtml = `
        <div style="position: fixed; top: 0; left: 0; right: 0; bottom: 0; 
                    background: rgba(0,0,0,0.5); display: flex; align-items: center; 
                    justify-content: center; z-index: 1000; font-family: Inter, sans-serif;">
            <div style="background: white; padding: 30px; border-radius: 12px; 
                        max-width: 600px; width: 90%; max-height: 80vh; overflow-y: auto;">
                <h3 style="margin-top: 0; color: #1f2937;">📧 Template Preview</h3>
                <div style="background: #f9fafb; padding: 20px; border-radius: 8px; 
                            margin: 20px 0; white-space: pre-wrap; line-height: 1.6; 
                            color: #4b5563; font-size: 14px;">
                    ${esc(sampleEmail)}
                </div>
                <button onclick="closePreview()" class="btn btn-primary" style="width: 100%;">
                    ✓ Close Preview
                </button>
            </div>
        </div>
    `;
    
    var previewDiv = document.createElement("div");
    previewDiv.id = "template-preview";
    previewDiv.innerHTML = previewHtml;
    document.body.appendChild(previewDiv);
}

function closePreview() {
    var preview = document.getElementById("template-preview");
    if (preview) preview.remove();
}

/**
 * Display decision cards for candidates.
 */
function renderDecisionCards(candidates) {
    var container = document.getElementById("decision-cards");
    if (!container) return;
    
    container.innerHTML = "";
    
    candidates.forEach(function (c, index) {
        var card = document.createElement("div");
        card.className = "decision-card";
        card.id = "decision-card-" + c.id;
        card.style.cssText = `
            background: #f9fafb;
            border: 1px solid #e5e7eb;
            border-radius: 8px;
            padding: 15px;
            margin-bottom: 10px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        `;
        
        var currentDecision = c.decision || "pending";
        var suitableColor = currentDecision === "suitable" ? "#22c55e" : "#d1d5db";
        var notSuitableColor = currentDecision === "not_suitable" ? "#ef4444" : "#d1d5db";
        
        card.innerHTML = `
            <div>
                <strong>${esc(c.name)}</strong>
                <span style="font-size: 12px; color: #6b7280; margin-left: 10px;">${esc(c.email)}</span>
                <div style="font-size: 13px; color: #6b7280; margin-top: 5px;">
                    Score: ${c.score}%
                </div>
            </div>
            <div style="display: flex; gap: 8px;">
                <button onclick="setDecision(${c.id}, 'suitable')" 
                    style="background: ${suitableColor}; color: white; border: none; 
                           padding: 8px 12px; border-radius: 6px; cursor: pointer; 
                           font-weight: bold; font-size: 12px;">
                    ✓ Suitable
                </button>
                <button onclick="setDecision(${c.id}, 'not_suitable')" 
                    style="background: ${notSuitableColor}; color: white; border: none; 
                           padding: 8px 12px; border-radius: 6px; cursor: pointer; 
                           font-weight: bold; font-size: 12px;">
                    ✗ Not Suitable
                </button>
            </div>
        `;
        
        container.appendChild(card);
    });
}

/**
 * Set decision for a candidate.
 */
async function setDecision(candidateId, decision) {
    try {
        var response = await fetch("/set-decision", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                candidate_id: candidateId,
                decision: decision
            })
        });
        
        var data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || "Failed to set decision");
        }
        
        showToast("Decision saved", "success");
        
        // Update UI
        var card = document.getElementById("decision-card-" + candidateId);
        if (card) {
            var buttons = card.querySelectorAll("button");
            if (buttons[0]) buttons[0].style.background = "#d1d5db";
            if (buttons[1]) buttons[1].style.background = "#d1d5db";

            if (decision === "suitable" && buttons[0]) {
                buttons[0].style.background = "#22c55e";
            }
            else if (decision === "not_suitable" && buttons[1]) {
                buttons[1].style.background = "#ef4444";
            }
        }
    } catch (error) {
        showToast("Error: " + error.message, "error");
    }
}

/**
 * Send feedback emails to rejected candidates.
 */
async function sendFeedbackEmails() {
    var template = document.getElementById("email-template").value.trim();
    var subject = document.getElementById("email-subject-input").value.trim();
    
    if (!template) {
        showToast("Please create an email template", "error");
        return;
    }
    
    if (!subject) {
        showToast("Please enter an email subject", "error");
        return;
    }
    
    // Validate template
    if (!template.includes("{{candidate_name}}") || !template.includes("{{report_link}}")) {
        showToast("Template must include {{candidate_name}} and {{report_link}}", "error");
        return;
    }
    
    showLoading("Sending feedback emails to rejected candidates...");
    
    try {
        var response = await fetch("/send-feedback", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                decision_filter: "not_suitable",
                subject: subject,
                template: template
            })
        });
        
        var data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || "Failed to send emails");
        }
        
        // Display results
        displayEmailResults(data);
        showToast(`✓ Emails sent! Sent: ${data.sent_count}, Failed: ${data.failed_count}`, 
                  data.failed_count === 0 ? "success" : "warning");
    } catch (error) {
        showToast("Error: " + error.message, "error");
    } finally {
        hideLoading();
    }
}

/**
 * Display email sending results.
 */
function displayEmailResults(data) {
    var resultsDiv = document.getElementById("email-results");
    var content = document.getElementById("email-results-content");
    
    var html = `
        <div style="margin-bottom: 15px;">
            <p style="margin: 0; font-size: 14px;">
                <strong>Total Sent:</strong> ${data.sent_count} 
                <strong style="margin-left: 20px;">Failed:</strong> ${data.failed_count}
            </p>
        </div>
    `;
    
    if (data.results && data.results.length > 0) {
        html += '<div style="max-height: 400px; overflow-y: auto;">';
        data.results.forEach(function (r) {
            var statusIcon = r.status === "sent" ? "✓" : "✗";
            var statusColor = r.status === "sent" ? "#22c55e" : "#ef4444";
            
            html += `
                <div style="padding: 10px; background: #f3f4f6; margin: 8px 0; border-radius: 4px;">
                    <div style="display: flex; justify-content: space-between;">
                        <span><strong>${esc(r.name)}</strong> (${esc(r.email)})</span>
                        <span style="color: ${statusColor}; font-weight: bold;">${statusIcon} ${r.status}</span>
                    </div>
                    ${r.report_link ? `<div style="font-size: 12px; color: #6b7280; margin-top: 5px;">
                        Report: <span style="font-family: monospace; font-size: 11px;">${r.report_link}</span>
                    </div>` : ''}
                </div>
            `;
        });
        html += '</div>';
    }
    
    content.innerHTML = html;
    resultsDiv.style.display = "block";
}

/**
 * Show email section in recruiter mode.
 */
function showEmailSection() {
    var emailSection = document.getElementById("email-section");
    if (emailSection) {
        emailSection.style.display = "block";
        
        // Load default template
        loadDefaultTemplate();
        
        // Load candidates for decision making
        loadCandidatesForEmail();
        
        emailSection.scrollIntoView({ behavior: "smooth", block: "start" });
    }
}

/**
 * Load candidates for email section.
 */
async function loadCandidatesForEmail() {
    try {
        var response = await fetch("/candidates");
        var candidates = await response.json();
        
        if (candidates && candidates.length > 0) {
            renderDecisionCards(candidates);
        }
    } catch (error) {
        console.error("Failed to load candidates:", error);
    }
}

// Show email section when analysis is complete
document.addEventListener("DOMContentLoaded", function () {
    // After renderCandidateCards, show email section
    var originalRenderCandidateCards = window.renderCandidateCards;
    window.renderCandidateCards = function (results) {
        originalRenderCandidateCards(results);
        showEmailSection();
    };
});
