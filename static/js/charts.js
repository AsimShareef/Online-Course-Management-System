/* * MaiSQL MOOC Platform - Analytics
 * Powered by Chart.js for the Data Analyst Dashboard
 */

// Function to render the Enrollment Bar Chart
function renderEnrollmentChart(canvasId, labels, dataPoints) {
    const ctx = document.getElementById(canvasId).getContext('2d');
    
    // Coursera-style blue palette
    const gradient = ctx.createLinearGradient(0, 0, 0, 400);
    gradient.addColorStop(0, 'rgba(0, 86, 210, 0.8)');   // #0056D2
    gradient.addColorStop(1, 'rgba(0, 86, 210, 0.2)');

    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Total Active Enrollments',
                data: dataPoints,
                backgroundColor: gradient,
                borderColor: '#0056D2',
                borderWidth: 1,
                borderRadius: 4,
                barPercentage: 0.6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: '#1f1f1f',
                    padding: 10,
                    cornerRadius: 4
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    grid: { borderDash: [2, 4], color: '#e0e0e0' },
                    ticks: { font: { family: "'Open Sans', sans-serif" } }
                },
                x: {
                    grid: { display: false },
                    ticks: { font: { family: "'Open Sans', sans-serif" } }
                }
            }
        }
    });
}

// Function to render Performance Distribution (Doughnut)
function renderPerformanceChart(canvasId, dataPoints) {
    const ctx = document.getElementById(canvasId).getContext('2d');
    
    new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Excellent (>85%)', 'Good (60-85%)', 'Needs Improvement (<60%)'],
            datasets: [{
                data: dataPoints, // Expect array [high, mid, low]
                backgroundColor: [
                    '#2A8358', // Green (Success)
                    '#E6AA00', // Yellow (Warning)
                    '#D32F2F'  // Red (Danger)
                ],
                borderWidth: 0,
                hoverOffset: 4
            }]
        },
        options: {
            responsive: true,
            cutout: '70%',
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: { usePointStyle: true, padding: 20 }
                }
            }
        }
    });
}