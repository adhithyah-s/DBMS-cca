document.addEventListener('DOMContentLoaded', () => {
  const form = document.querySelector('form.counter');
  if (form) {
    function updateEstimate() {
      const fields = form.elements;
      if (fields.amount_paid) {
        document.querySelector('#token-estimate').textContent =
          Math.floor(Number(fields.amount_paid.value) / 10) + ' tokens';
      } else if (fields.score) {
        const score = Number(fields.score.value);
        const tickets = Math.floor(score / 10) + (score >= 1000 ? 50 : 0);
        document.querySelector('#ticket-estimate').textContent = tickets + ' tickets';
      } else if (fields.quantity) {
        const option = fields.prize_id.selectedOptions[0];
        const cost = Number(option?.dataset.cost || 0) * Number(fields.quantity.value);
        document.querySelector('#claim-estimate').textContent = cost + ' tickets required';
      }
    }
    form.addEventListener('input', updateEstimate);
    updateEstimate();
  }
  const canvas = document.querySelector('#revenue-chart');
  if (canvas && window.Chart) {
    const data = JSON.parse(document.querySelector('#revenue-data').textContent);
    Chart.defaults.color = '#d8d6df';
    new Chart(canvas, {
      type: 'bar',
      data: {
        labels: data.map(row => row.name),
        datasets: [{label: 'Revenue (₹)', data: data.map(row => Number(row.revenue_rs)),
                    backgroundColor: '#6ce8e0', borderRadius: 3}]
      },
      options: {responsive: true, maintainAspectRatio: false,
                scales: {y: {beginAtZero: true}}, plugins: {legend: {display: false}}}
    });
  }
});
