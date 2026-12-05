const API = `${window.API_BASE_URL}/api/movies`;

const form = document.getElementById('movie-form');
const table = document.getElementById('movies');
const message = document.getElementById('message');
const saveButton = document.getElementById('save');
const cancelButton = document.getElementById('cancel');
const fields = {
    title: document.getElementById('title'),
    year: document.getElementById('year'),
    genre: document.getElementById('genre'),
    rating: document.getElementById('rating'),
    watched: document.getElementById('watched'),
};

let editingId = null;

async function request(url, options) {
    const response = await fetch(url, options);
    if (!response.ok) {
        throw new Error(`Помилка сервера: ${response.status}`);
    }
    // DELETE returns 204 with an empty body
    return response.status === 204 ? null : response.json();
}

function showError(error) {
    message.textContent = error.message;
}

async function loadMovies() {
    const movies = await request(API);
    table.replaceChildren(...movies.map(createRow));
}

function createRow(movie) {
    const row = document.createElement('tr');
    const values = [
        movie.title,
        movie.year,
        movie.genre ?? '',
        movie.rating ?? '',
        movie.watched ? 'так' : 'ні',
    ];

    for (const value of values) {
        const cell = document.createElement('td');
        cell.textContent = value;
        row.append(cell);
    }

    const actions = document.createElement('td');
    actions.append(
        createButton('Редагувати', () => startEdit(movie)),
        createButton('Видалити', () => deleteMovie(movie.id)),
    );
    row.append(actions);
    return row;
}

function createButton(text, onClick) {
    const button = document.createElement('button');
    button.textContent = text;
    button.addEventListener('click', onClick);
    return button;
}

function startEdit(movie) {
    editingId = movie.id;
    fields.title.value = movie.title;
    fields.year.value = movie.year;
    fields.genre.value = movie.genre ?? '';
    fields.rating.value = movie.rating ?? '';
    fields.watched.checked = movie.watched;
    saveButton.textContent = 'Зберегти';
    cancelButton.hidden = false;
}

function resetForm() {
    editingId = null;
    form.reset();
    saveButton.textContent = 'Додати';
    cancelButton.hidden = true;
}

async function saveMovie(event) {
    event.preventDefault();
    message.textContent = '';

    const movie = {
        title: fields.title.value,
        year: Number(fields.year.value),
        genre: fields.genre.value || null,
        rating: fields.rating.value === '' ? null : Number(fields.rating.value),
        watched: fields.watched.checked,
    };

    try {
        await request(editingId === null ? API : `${API}/${editingId}`, {
            method: editingId === null ? 'POST' : 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(movie),
        });
        resetForm();
        await loadMovies();
    } catch (error) {
        showError(error);
    }
}

async function deleteMovie(id) {
    message.textContent = '';
    try {
        await request(`${API}/${id}`, { method: 'DELETE' });
        if (id === editingId) {
            resetForm();
        }
        await loadMovies();
    } catch (error) {
        showError(error);
    }
}

form.addEventListener('submit', saveMovie);
cancelButton.addEventListener('click', resetForm);
loadMovies().catch(showError);