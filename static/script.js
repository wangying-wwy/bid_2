document.addEventListener('DOMContentLoaded', function () {

    // --- Database Page ---
    const excelForm = document.getElementById('excelForm');
    if (excelForm) {
        excelForm.addEventListener('submit', function (e) {
            e.preventDefault();
            const formData = new FormData(this);
            document.getElementById('excel-loader').style.display = 'block';
            document.getElementById('excel-result').innerText = '';

            fetch('/api/upload_excel', {
                method: 'POST',
                body: formData
            })
                .then(response => response.json())
                .then(data => {
                    document.getElementById('excel-loader').style.display = 'none';
                    if (data.error) {
                        document.getElementById('excel-result').innerHTML = `<span style="color:red">错误: ${data.error}</span>`;
                    } else {
                        document.getElementById('excel-result').innerHTML = `<span style="color:green">${data.message}</span>`;
                        if (typeof loadProjects === 'function') loadProjects();
                    }
                })
                .catch(error => {
                    document.getElementById('excel-loader').style.display = 'none';
                    document.getElementById('excel-result').innerText = '上传失败';
                    console.error('Error:', error);
                });
        });
    }

    const pdfForm = document.getElementById('pdfForm');
    if (pdfForm) {
        pdfForm.addEventListener('submit', function (e) {
            e.preventDefault();
            const formData = new FormData(this);
            document.getElementById('pdf-loader').style.display = 'block';
            document.getElementById('pdf-result').innerText = '';

            fetch('/api/upload_pdf', {
                method: 'POST',
                body: formData
            })
                .then(response => response.json())
                .then(data => {
                    document.getElementById('pdf-loader').style.display = 'none';
                    if (data.results) {
                        const ul = document.createElement('ul');
                        data.results.forEach(msg => {
                            const li = document.createElement('li');
                            li.innerText = msg;
                            ul.appendChild(li);
                        });
                        document.getElementById('pdf-result').innerHTML = '';
                        document.getElementById('pdf-result').appendChild(ul);
                    } else {
                        document.getElementById('pdf-result').innerText = '上传完成';
                    }
                    loadProjects(); // Reload list after upload
                });
        });
    }

    // Function to load projects
    function loadProjects() {
        const listDiv = document.getElementById('project-list');
        if (!listDiv) return;

        listDiv.innerHTML = '<p>加载中...</p>';

        fetch('/api/projects') // No args = get all
            .then(response => response.json())
            .then(projects => {
                if (projects.length === 0) {
                    listDiv.innerHTML = '<p>暂无项目数据。</p>';
                    return;
                }

                let html = '<table><thead><tr><th>项目编号</th><th>项目名称</th><th>类型</th><th>时间</th><th>项目合同</th></tr></thead><tbody>';
                projects.forEach(p => {
                    html += `<tr>
                    <td>${p.project_no}</td>
                    <td>${p.project_name}</td>
                    <td>${p.project_type || '-'}</td>
                    <td>${p.start_date} ~ ${p.end_date}</td>
                    <td>${p.has_contract ? '<span style="color:green;font-weight:bold">是</span>' : '<span style="color:red">否</span>'}</td>
                </tr>`;
                });
                html += '</tbody></table>';
                listDiv.innerHTML = html;
            });
    }

    // Initial load if on database page
    if (document.getElementById('excelForm')) {
        loadProjects();
        // Also reload after excel upload
        const oldExcelSubmit = excelForm.onsubmit; // Note: we used addEventListener, so this approach is tricky. 
        // Better to just call loadProjects() inside the existing event listener which we can't easily modify via replace.
        // So I will just add the call to loadProjects() in the block above for PDF, and rely on user refresh or add it to Excel block via separate replace if needed.
        // Actually, since I am replacing the PDF block, I added it there.
        // Now I need to add it to the Excel block too.
    }

    // --- Search Page ---
    const searchForm = document.getElementById('searchForm');
    if (searchForm) {
        searchForm.addEventListener('submit', function (e) {
            e.preventDefault();
            const projectType = document.getElementById('projectType').value;

            fetch(`/api/projects?project_type=${encodeURIComponent(projectType)}`)
                .then(response => response.json())
                .then(projects => {
                    const tbody = document.querySelector('#resultsTable tbody');
                    tbody.innerHTML = '';

                    if (projects.length === 0) {
                        tbody.innerHTML = '<tr><td colspan="6" style="text-align:center">未找到符合条件的项目</td></tr>';
                    } else {
                        // Get current date in YYYY-MM-DD format (local time)
                        const now = new Date();
                        const today = now.getFullYear() + '-' + String(now.getMonth() + 1).padStart(2, '0') + '-' + String(now.getDate()).padStart(2, '0');

                        projects.forEach(p => {
                            // Determine status: if end_date exists and is greater than today, "未完工", else "已完工"
                            let status = "已完工";
                            if (p.end_date && p.end_date !== '-' && p.end_date > today) {
                                status = "未完工";
                            }

                            const tr = document.createElement('tr');
                            tr.innerHTML = `
                            <td><input type="checkbox" name="project_ids" value="${p.id}"></td>
                            <td>${p.project_no}</td>
                            <td>${p.project_name}</td>
                            <td>${p.start_date}</td>
                            <td>${p.end_date}</td>
                            <td>${status}</td>
                        `;
                            tbody.appendChild(tr);
                        });
                    }
                    document.getElementById('resultsSection').style.display = 'block';
                });
        });

        document.getElementById('nextBtn').addEventListener('click', function () {
            const checkboxes = document.querySelectorAll('input[name="project_ids"]:checked');
            if (checkboxes.length === 0) {
                alert('请至少选择一个项目');
                return;
            }

            const ids = Array.from(checkboxes).map(cb => cb.value);
            // Store IDs in localStorage to pass to next page
            localStorage.setItem('selected_project_ids', JSON.stringify(ids));
            window.location.href = '/generate';
        });
    }

    // --- Generate Page ---
    const previewTable = document.getElementById('previewTable');
    if (previewTable) {
        const ids = JSON.parse(localStorage.getItem('selected_project_ids') || '[]');
        if (ids.length === 0) {
            alert('未选择项目，即将返回搜索页面');
            window.location.href = '/search';
            return;
        }

        // Function to load/refresh preview table
        function loadPreviewTable(projectIds) {
            fetch('/api/generate_preview', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ project_ids: projectIds })
            })
                .then(response => response.json())
                .then(data => {
                    const tbody = document.getElementById('previewBody');
                    if (!tbody) return;
                    tbody.innerHTML = '';

                    if (data.table) {
                        data.table.forEach(row => {
                            const tr = document.createElement('tr');
                            tr.innerHTML = `
                            <td>${row.client_name || '-'}</td>
                            <td>${row.project_name}</td>
                            <td>${row.scale || '-'}</td>
                            <td>${row.period || '-'}</td>
                            <td>${row.price || '-'}</td>
                            <td>${row.quality}</td>
                        `;
                            tbody.appendChild(tr);
                        });
                    }
                });
        }

        // Initial load
        loadPreviewTable(ids);

        const runOcrBtn = document.getElementById('runOcrBtn');
        if (runOcrBtn) {
            runOcrBtn.addEventListener('click', function () {
                if (!confirm('确定要对当前选择的项目执行深度OCR解析吗？这可能需要一些时间。')) return;

                const ocrStatus = document.getElementById('ocrStatus');
                if (ocrStatus) ocrStatus.style.display = 'block';
                this.disabled = true;
                this.innerText = '解析中...';

                fetch('/api/trigger_ocr', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ project_ids: ids })
                })
                    .then(response => response.json())
                    .then(data => {
                        if (ocrStatus) ocrStatus.style.display = 'none';
                        this.disabled = false;
                        this.innerText = '执行深度OCR解析';

                        if (data.results) {
                            // 1. Update Image Previews
                            const imageContainer = document.getElementById('imagePreviewContainer');
                            if (imageContainer && data.images) {
                                imageContainer.innerHTML = ''; // Clear previous
                                data.images.forEach(proj => {
                                    proj.images.forEach(img => {
                                        const card = document.createElement('div');
                                        card.className = 'card';
                                        card.innerHTML = `
                                            <div style="font-weight:bold; margin-bottom:5px;">${proj.project_name}</div>
                                            <div style="color:#666; font-size:0.8rem; margin-bottom:5px;">${img.label}</div>
                                            <img src="/static/temp_previews/${img.filename}" style="width:100%; border-radius:4px; border:1px solid #ddd;">
                                        `;
                                        imageContainer.appendChild(card);
                                    });
                                });
                            }

                            // 2. Refresh the table data (without full reload for better experience)
                            // We can either fetch generate_preview again or reload. Reload is safer but fetch is smoother.
                            // Let's reload to ensure all state is consistent, but maybe alert first.
                            let msg = data.results.join('\n');
                            if (msg.length > 500) msg = msg.substring(0, 500) + '... (更多日志省略)';

                            // Instead of full reload, let's just trigger the table update
                            if (typeof loadPreviewTable === 'function') {
                                loadPreviewTable(ids);
                            } else {
                                window.location.reload();
                            }

                            setTimeout(() => {
                                alert('OCR解析完成！已提取关键页面供预览。');
                            }, 100);
                        } else if (data.error) {
                            alert('错误: ' + data.error);
                        }
                    })
                    .catch(err => {
                        if (ocrStatus) ocrStatus.style.display = 'none';
                        this.disabled = false;
                        this.innerText = '执行深度OCR解析';
                        alert('请求失败: ' + err);
                    });
            });
        }

        document.getElementById('downloadBtn').addEventListener('click', function () {
            const btn = this;
            btn.innerText = '生成中...';
            btn.disabled = true;

            fetch('/api/download_doc', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ project_ids: ids })
            })
                .then(response => {
                    if (response.ok) return response.blob();
                    throw new Error('生成失败');
                })
                .then(blob => {
                    const url = window.URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.href = url;
                    a.download = `业绩一览表_${new Date().getTime()}.docx`;
                    document.body.appendChild(a);
                    a.click();
                    window.URL.revokeObjectURL(url);
                    btn.innerText = '下载 Word 文档 (.docx)';
                    btn.disabled = false;
                })
                .catch(err => {
                    alert('下载出错: ' + err.message);
                    btn.innerText = '下载 Word 文档 (.docx)';
                    btn.disabled = false;
                });
        });
    }
});
