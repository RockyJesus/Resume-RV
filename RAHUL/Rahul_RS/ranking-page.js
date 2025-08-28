document.addEventListener('DOMContentLoaded', async () => {
    const response = await fetch('http://localhost:3000/api/rankings');
    const rankings = await response.json();

    const rankingList = document.getElementById('ranking-list');
    rankingList.innerHTML = '';

    rankings.forEach((candidate, index) => {
        const card = document.createElement('div');
        card.className = 'bg-gray-50 p-4 rounded-lg flex items-center justify-between';
        card.innerHTML = `
            <div class="flex items-center">
                <span class="text-2xl font-bold text-gray-500 mr-4">${index + 1}</span>
                <div>
                    <p class="font-semibold text-lg text-gray-800">${candidate.fullName}</p>
                    <p class="text-sm text-gray-500">${candidate.email}</p>
                </div>
            </div>
            <p class="text-2xl font-bold text-blue-500">${candidate.overall_score.toFixed(2)}%</p>
        `;
        rankingList.appendChild(card);
    });
});
