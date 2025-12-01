const map = L.map('map').setView([48.85, 2.35], 6);
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; <a href="http://www.openstreetmap.org/copyright">OpenStreetMap</a>'
}).addTo(map);

function showAlert(message, type = "success") {
    const alertsContainer = document.getElementById("alerts");
    alertsContainer.innerHTML = `
        <div class="alert alert-${type} alert-dismissible fade show" role="alert">
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
        </div>
    `;
}

document.getElementById("loadHikingRoute").addEventListener("click", async function() {
    const alertsContainer = document.getElementById("alerts");
    alertsContainer.innerHTML = "";
    const hikingRouteRef = document.getElementById("hikingRouteRef").value.trim();
    if (!hikingRouteRef) {
        showAlert("Veuillez saisir la référence d'un itinéraire !", "warning");
        return;
    }
    const response = await fetch(`/hiking-route/${hikingRouteRef}`);
    if (!response.ok) {
        showAlert("Impossible de charger l'itinéraire ...", "danger");
        return;
    }
    const data = await response.json();
    showAlert("Données reçues avec succès !", "success");
});