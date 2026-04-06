/*
    let url = new URL("http://localhost:5000/search"), params = { "q": search_query };
    Object.keys(params).forEach(key => url.searchParams.append(key, params[key]));
    fetch(url, {
        method: "GET",
        headers: {
            Accept: "application/json"
    }
    }).then(
        response => response.json().then(json => {
            if (response.status === 200) {
                searchResultUpdate(json);
            }
        })
    );

    let url = new URL(`http://localhost:5000/articles/{article_id}`);
    ...
*/
const button = document.getElementById('click-me');
button.addEventListener('click', (event) => {
    event.preventDefault();
    fetch('http://localhost:5000/articles/1/bookmark?on=false', {
        method: 'PUT',
        headers: {
            Accept: 'application/json',
            Authorization: 'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1aWQiOjF9.kWqSb2URSOfvIcRhCXU3-i-UAiUcjv0vnNtBlggm3j8'
        }
    })
});