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