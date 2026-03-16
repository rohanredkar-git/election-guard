import React, { useState, useEffect } from 'react';

import { useParams } from 'react-router';


/*
    let url = new URL(`http://localhost:5000/articles/{article_id}`);
*/

const Search = () => {
    const { search } = useParams();

    const [results, resultUpdate] = useState([]);

    useEffect(() => {
        let url = new URL("http://localhost:5000/search"), params = { "q": search };
        Object.keys(params).forEach(key => url.searchParams.append(key, params[key]));
        fetch(url, {
            method: "GET",
            headers: {
                Accept: "application/json"
        }
        }).then(
            response => response.json().then(json => {
                if (response.status === 200) {
                    resultUpdate(json);
                }
            })
        );
    }, [search]);

    return (
        <div className="searchPage">
            <h1>Search Page</h1>
            <div>{search}</div>
            <SearchBar />
            <div className="searchPanel">{results.map((result) => (
                    <Result id={result.id} name={result.name} price={result.price}/>
            ))}</div>
        </div>
    );
}

export default Search;