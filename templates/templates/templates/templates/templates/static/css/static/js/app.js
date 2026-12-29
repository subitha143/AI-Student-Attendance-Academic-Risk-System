
function makeRiskChart(canvasId, counts) {
    const canvas = document.getElementById(canvasId);

    if (!canvas || typeof Chart === "undefined") return;

    new Chart(canvas, {
        type: "doughnut",

        data: {
            labels: ["Low risk", "Medium risk", "High risk"],

            datasets: [{
                data: [
                    counts.Low || 0,
                    counts.Medium || 0,
                    counts.High || 0
                ],

                backgroundColor: [
                    "#18a879",
                    "#e8a23a",
                    "#e45e68"
                ],

                borderWidth: 0,
                hoverOffset: 5
            }]
        },

        options: {
            maintainAspectRatio: false,
            cutout: "72%",

            plugins: {
                legend: {
                    position: "bottom",

                    labels: {
                        usePointStyle: true,
                        boxWidth: 7,
                        padding: 18,
                        color: "#64748b",

                        font: {
                            family: "Inter",
                            size: 11
                        }
                    }
                }
            }
        }
    });
}
