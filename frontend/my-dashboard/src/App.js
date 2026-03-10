import React, { useState } from 'react';
import { Heart, Search, Download } from 'lucide-react';

const ArticlesDashboard = () => {
  const [currentTab, setCurrentTab] = useState('home');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCountry, setSelectedCountry] = useState('all');
  const [scoreRange, setScoreRange] = useState([0, 100]);
  const [savedArticles, setSavedArticles] = useState([]);
  const [selectedArticle, setSelectedArticle] = useState(null);

  const articles = [
    {
      id: 1,
      headline: "Election Commission Releases Official Voter Registration Numbers for 2026 Cycle",
      preview: "The Federal Election Commission released comprehensive voting statistics on Tuesday showing record voter registration levels across all demographic groups. Election officials reported processing 127 million voter registrations nationwide, representing a 3.2% increase from the 2024 election cycle. The report also noted improvements in voter verification systems and reduced processing times in key swing states.\n\nState election directors praised the efficiency gains, noting that new digital registration systems have streamlined the process considerably. The average verification time has decreased from 14 days in 2024 to just 8 days in the current cycle, allowing more citizens to participate in the democratic process. Young voters aged 18-29 showed particularly strong engagement, with registration rates up 5.8% compared to the previous election.\n\nThe commission's comprehensive analysis examined registration patterns across urban, suburban, and rural areas. Metropolitan regions showed balanced growth across party affiliations, while rural areas demonstrated increased engagement among previously underrepresented demographics. Election security measures have been enhanced with multi-factor verification protocols and real-time fraud detection systems.\n\nOfficials emphasized that voter access remained a priority while maintaining election integrity. New polling locations were established in underserved communities, reducing average travel distances for voters. Accessibility improvements for voters with disabilities included expanded early voting periods and enhanced accommodations at polling places.\n\nThe report highlighted successful interstate coordination efforts that reduced duplicate registrations and improved data accuracy. Election administrators credited training programs and technology upgrades for the improved performance metrics. Early indicators suggest continued momentum heading into the general election period, with officials optimistic about achieving even higher participation rates.\n\nTransparency initiatives allowed election observers from both parties to monitor the registration process, building public confidence in election administration. The commission plans to publish detailed demographic breakdowns and county-level data next month, providing communities with granular insights into voter registration trends.",
      sentiment: "Neutral",
      score: 15,
      country: "United States"
    },
    {
      id: 2,
      headline: "Candidate Proposes Major Healthcare Reform During Campaign Trail Stop",
      preview: "Democratic candidate Senator Michelle Park unveiled a comprehensive healthcare proposal during a rally in Ohio, emphasizing accessibility and cost reduction. The plan includes expansion of preventive care coverage and negotiated pharmaceutical pricing mechanisms. Political analysts suggest the proposal could reshape the healthcare debate in the upcoming election. The senator's team estimates the plan would reduce average family healthcare costs by approximately $3,200 annually while maintaining coverage for pre-existing conditions.",
      sentiment: "Positive",
      score: 32,
      country: "United States"
    },
    {
      id: 3,
      headline: "Opposition Party EXPOSED for Backroom Deals and Corrupt Schemes",
      preview: "Shocking evidence reveals that opposition party elites have been making dangerous backroom deals that DESTROY the values this country was founded on! These corrupt politicians are selling out to special interests and foreign powers while ordinary Americans suffer. If voters don't wake up NOW, democracy itself will be DESTROYED by these traitors. Anonymous whistleblowers claim to have documents proving these conspiracies, though independent verification of the allegations has not yet been completed.",
      sentiment: "Highly Negative",
      score: 89,
      country: "United States"
    },
    {
      id: 4,
      headline: "Campaign Finance Dispute Raises Questions About Super PAC Spending",
      preview: "A nonprofit advocacy group filed a complaint with the Federal Elections Commission regarding undisclosed funding sources for a Super PAC supporting the leading presidential candidate. The complaint alleges potential violations of campaign finance disclosure requirements introduced in 2010. Election watchdogs and partisan observers have differing interpretations of whether the expenditures comply with current regulations.",
      sentiment: "Mixed",
      score: 58,
      country: "United States"
    }
  ];

  const toggleSave = (article) => {
    setSavedArticles(prev => 
      prev.some(a => a.id === article.id)
        ? prev.filter(a => a.id !== article.id)
        : [...prev, article]
    );
  };

  const isSaved = (articleId) => savedArticles.some(a => a.id === articleId);

  const filteredArticles = (articles).filter(article => {
    const matchesSearch = article.headline.toLowerCase().includes(searchQuery.toLowerCase()) ||
                         article.preview.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesCountry = selectedCountry === 'all' || article.country === selectedCountry;
    const matchesScore = article.score >= scoreRange[0] && article.score <= scoreRange[1];
    
    return matchesSearch && matchesCountry && matchesScore;
  });

  const displayArticles = currentTab === 'home' ? filteredArticles : savedArticles;

  const getScoreColor = (score) => {
    if (score >= 80) return '#ef4444';
    if (score >= 60) return '#f97316';
    if (score >= 40) return '#eab308';
    return '#22c55e';
  };

  const getScoreLabel = (score) => {
    if (score >= 80) return 'CRITICAL';
    if (score >= 60) return 'HIGH';
    if (score >= 40) return 'MEDIUM';
    return 'LOW';
  };

  const countries = ['all', ...new Set(articles.map(a => a.country))];

  const downloadReport = (article) => {
    const report = `Article: ${article.headline}\nCredibility Score: ${article.score}\nStatus: ${getScoreLabel(article.score)}\n\nPreview:\n${article.preview}`;
    const element = document.createElement('a');
    element.setAttribute('href', 'data:text/plain;charset=utf-8,' + encodeURIComponent(report));
    element.setAttribute('download', `article-report-${article.id}.txt`);
    element.style.display = 'none';
    document.body.appendChild(element);
    element.click();
    document.body.removeChild(element);
  };

  // If article is selected, show full article view
  if (selectedArticle) {
    return (
      <div style={{
        minHeight: '100vh',
        background: 'linear-gradient(135deg, #0f172a 0%, #1e293b 100%)',
        fontFamily: '"Segoe UI", "Trebuchet MS", sans-serif'
      }}>
        {/* Top Navigation */}
        <div style={{
          background: 'rgba(15, 23, 42, 0.95)',
          borderBottom: '1px solid rgba(148, 163, 184, 0.2)',
          padding: '1rem 2rem',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          position: 'sticky',
          top: 0,
          zIndex: 100
        }}>
          <button
            onClick={() => setSelectedArticle(null)}
            style={{
              background: 'rgba(30, 41, 59, 0.8)',
              border: '1px solid rgba(148, 163, 184, 0.2)',
              color: '#f1f5f9',
              padding: '0.5rem 1rem',
              borderRadius: '0.375rem',
              cursor: 'pointer',
              fontSize: '0.9rem',
              fontWeight: '600',
              transition: 'all 0.2s ease'
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.background = 'rgba(30, 41, 59, 1)';
              e.currentTarget.style.borderColor = 'rgba(148, 163, 184, 0.4)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = 'rgba(30, 41, 59, 0.8)';
              e.currentTarget.style.borderColor = 'rgba(148, 163, 184, 0.2)';
            }}
          >
            ← Back
          </button>

          {/* Search Bar */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            background: 'rgba(30, 41, 59, 0.8)',
            border: '1px solid rgba(148, 163, 184, 0.2)',
            borderRadius: '0.5rem',
            padding: '0.5rem 1rem',
            gap: '0.5rem',
            minWidth: '300px'
          }}>
            <Search size={18} color="#94a3b8" />
            <input
              type="text"
              placeholder="Search articles..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              style={{
                background: 'none',
                border: 'none',
                color: '#f1f5f9',
                fontSize: '0.95rem',
                outline: 'none',
                flex: 1,
                padding: 0
              }}
            />
          </div>


        </div>

        {/* Article Content */}
        <div style={{
          padding: '2rem',
          maxWidth: '900px',
          margin: '0 auto'
        }}>
          <article style={{
            background: 'rgba(30, 41, 59, 0.8)',
            border: '1px solid rgba(148, 163, 184, 0.2)',
            borderRadius: '0.75rem',
            padding: '3rem',
            color: '#f1f5f9'
          }}>
            <div style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'flex-start',
              gap: '1rem',
              marginBottom: '2rem'
            }}>
              <div style={{ flex: 1 }}>
                <h1 style={{
                  fontSize: '2.5rem',
                  fontWeight: '800',
                  margin: '0 0 1rem 0',
                  lineHeight: '1.3'
                }}>
                  {selectedArticle.headline}
                </h1>
                <div style={{
                  display: 'flex',
                  gap: '1rem',
                  flexWrap: 'wrap'
                }}>
                  <span style={{
                    background: 'rgba(59, 130, 246, 0.1)',
                    border: '1px solid rgba(59, 130, 246, 0.3)',
                    color: '#3b82f6',
                    padding: '0.4rem 0.8rem',
                    borderRadius: '0.375rem',
                    fontSize: '0.85rem',
                    fontWeight: '600'
                  }}>
                    Sentiment: {selectedArticle.sentiment}
                  </span>
                  <span style={{
                    background: 'rgba(148, 163, 184, 0.1)',
                    border: '1px solid rgba(148, 163, 184, 0.3)',
                    color: '#cbd5e1',
                    padding: '0.4rem 0.8rem',
                    borderRadius: '0.375rem',
                    fontSize: '0.85rem',
                    fontWeight: '600'
                  }}>
                    Country: {selectedArticle.country}
                  </span>
                </div>
              </div>
              
              <div style={{
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                gap: '1rem',
                minWidth: '140px',
                flexShrink: 0
              }}>
                <button
                  onClick={() => downloadReport(selectedArticle)}
                  style={{
                    background: 'rgba(59, 130, 246, 0.9)',
                    border: 'none',
                    color: '#f1f5f9',
                    padding: '0.5rem',
                    borderRadius: '0.375rem',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    transition: 'all 0.2s ease',
                    width: '40px',
                    height: '40px'
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.background = 'rgba(59, 130, 246, 1)';
                    e.currentTarget.style.transform = 'scale(1.1)';
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.background = 'rgba(59, 130, 246, 0.9)';
                    e.currentTarget.style.transform = 'scale(1)';
                  }}
                >
                  <Download size={20} />
                </button>
                
                <div style={{
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  gap: '0.5rem'
                }}>
                  <div style={{
                    fontSize: '2.5rem',
                    fontWeight: '900',
                    color: getScoreColor(selectedArticle.score),
                    textShadow: `0 0 20px ${getScoreColor(selectedArticle.score)}40`
                  }}>
                    {selectedArticle.score}
                  </div>
                  <div style={{
                    fontSize: '0.75rem',
                    fontWeight: '700',
                    letterSpacing: '0.05em',
                    color: getScoreColor(selectedArticle.score),
                    opacity: 0.8
                  }}>
                    {getScoreLabel(selectedArticle.score)}
                  </div>
                </div>

                <button
                  onClick={() => toggleSave(selectedArticle)}
                  style={{
                    background: 'none',
                    border: 'none',
                    cursor: 'pointer',
                    padding: '0.5rem',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    transition: 'all 0.2s ease'
                  }}
                  onMouseEnter={(e) => e.currentTarget.style.transform = 'scale(1.2)'}
                  onMouseLeave={(e) => e.currentTarget.style.transform = 'scale(1)'}
                >
                  <Heart
                    size={28}
                    color="#ef4444"
                    fill={isSaved(selectedArticle.id) ? '#ef4444' : 'none'}
                    style={{
                      transition: 'all 0.2s ease'
                    }}
                  />
                </button>
              </div>
            </div>

            <p style={{
              fontSize: '1.1rem',
              lineHeight: '1.8',
              color: '#e2e8f0',
              margin: 0,
              whiteSpace: 'pre-wrap'
            }}>
              {selectedArticle.preview}
            </p>
          </article>
        </div>
      </div>
    );
  }

  return (
    <div style={{
      minHeight: '100vh',
      background: 'linear-gradient(135deg, #0f172a 0%, #1e293b 100%)',
      fontFamily: '"Segoe UI", "Trebuchet MS", sans-serif'
    }}>
      {/* Top Navigation */}
      <div style={{
        background: 'rgba(15, 23, 42, 0.95)',
        borderBottom: '1px solid rgba(148, 163, 184, 0.2)',
        padding: '1rem 2rem',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        position: 'sticky',
        top: 0,
        zIndex: 100
      }}>
        {/* Tabs */}
        <div style={{ display: 'flex', gap: '2rem' }}>
          <button
            onClick={() => setCurrentTab('home')}
            style={{
              background: 'none',
              border: 'none',
              color: currentTab === 'home' ? '#f1f5f9' : '#64748b',
              fontSize: '1rem',
              fontWeight: '600',
              cursor: 'pointer',
              paddingBottom: '0.5rem',
              borderBottom: currentTab === 'home' ? '2px solid #3b82f6' : 'none',
              transition: 'all 0.3s ease'
            }}
          >
            Home
          </button>
          <button
            onClick={() => setCurrentTab('saved')}
            style={{
              background: 'none',
              border: 'none',
              color: currentTab === 'saved' ? '#f1f5f9' : '#64748b',
              fontSize: '1rem',
              fontWeight: '600',
              cursor: 'pointer',
              paddingBottom: '0.5rem',
              borderBottom: currentTab === 'saved' ? '2px solid #3b82f6' : 'none',
              transition: 'all 0.3s ease'
            }}
          >
            Saved {savedArticles.length > 0 && `(${savedArticles.length})`}
          </button>
        </div>

        {/* Search Bar */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          background: 'rgba(30, 41, 59, 0.8)',
          border: '1px solid rgba(148, 163, 184, 0.2)',
          borderRadius: '0.5rem',
          padding: '0.5rem 1rem',
          gap: '0.5rem',
          minWidth: '300px'
        }}>
          <Search size={18} color="#94a3b8" />
          <input
            type="text"
            placeholder="Search articles..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            style={{
              background: 'none',
              border: 'none',
              color: '#f1f5f9',
              fontSize: '0.95rem',
              outline: 'none',
              flex: 1,
              padding: 0
            }}
          />
        </div>
      </div>

      <div style={{ display: 'flex', minHeight: 'calc(100vh - 80px)' }}>
        {/* Left Sidebar - Filters */}
        {currentTab === 'home' && (
          <div style={{
            width: '250px',
            background: 'rgba(15, 23, 42, 0.8)',
            borderRight: '1px solid rgba(148, 163, 184, 0.2)',
            padding: '2rem 1.5rem',
            overflowY: 'auto'
          }}>
            <h3 style={{
              color: '#f1f5f9',
              fontSize: '0.9rem',
              fontWeight: '700',
              textTransform: 'uppercase',
              letterSpacing: '0.05em',
              marginBottom: '1.5rem',
              margin: '0 0 1.5rem 0'
            }}>
              Filters
            </h3>

            {/* Country Filter */}
            <div style={{ marginBottom: '2rem' }}>
              <label style={{
                color: '#cbd5e1',
                fontSize: '0.85rem',
                fontWeight: '600',
                display: 'block',
                marginBottom: '0.75rem'
              }}>
                Country
              </label>
              <select
                value={selectedCountry}
                onChange={(e) => setSelectedCountry(e.target.value)}
                style={{
                  width: '100%',
                  background: 'rgba(30, 41, 59, 0.8)',
                  border: '1px solid rgba(148, 163, 184, 0.2)',
                  color: '#f1f5f9',
                  padding: '0.5rem',
                  borderRadius: '0.375rem',
                  fontSize: '0.9rem',
                  cursor: 'pointer'
                }}
              >
                {countries.map(country => (
                  <option key={country} value={country}>
                    {country === 'all' ? 'All Countries' : country}
                  </option>
                ))}
              </select>
            </div>

            {/* Score Range Filter */}
            <div>
              <label style={{
                color: '#cbd5e1',
                fontSize: '0.85rem',
                fontWeight: '600',
                display: 'block',
                marginBottom: '0.75rem'
              }}>
                Credibility Score
              </label>
              <div style={{ marginBottom: '0.5rem' }}>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={scoreRange[0]}
                  onChange={(e) => setScoreRange([parseInt(e.target.value), scoreRange[1]])}
                  style={{
                    width: '100%',
                    cursor: 'pointer',
                    accentColor: '#3b82f6'
                  }}
                />
              </div>
              <div style={{ marginBottom: '0.5rem' }}>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={scoreRange[1]}
                  onChange={(e) => setScoreRange([scoreRange[0], parseInt(e.target.value)])}
                  style={{
                    width: '100%',
                    cursor: 'pointer',
                    accentColor: '#3b82f6'
                  }}
                />
              </div>
              <div style={{
                fontSize: '0.8rem',
                color: '#94a3b8',
                textAlign: 'center'
              }}>
                {scoreRange[0]} - {scoreRange[1]}
              </div>
            </div>
          </div>
        )}

        {/* Main Content */}
        <div style={{
          flex: 1,
          padding: '2rem',
          overflowY: 'auto'
        }}>
          <div style={{
            maxWidth: '1000px',
            margin: '0 auto'
          }}>
            {/* Header */}
            <div style={{
              marginBottom: '2rem',
              borderBottom: '2px solid rgba(148, 163, 184, 0.3)',
              paddingBottom: '1.5rem'
            }}>
              <h1 style={{
                fontSize: '2rem',
                fontWeight: '800',
                margin: '0 0 0.5rem 0',
                color: '#f1f5f9',
                letterSpacing: '-0.02em'
              }}>
                {currentTab === 'home' ? 'ElectionGuard' : 'Saved Articles'}
              </h1>
              <p style={{
                fontSize: '0.9rem',
                color: '#94a3b8',
                margin: '0',
                fontWeight: '500'
              }}>
                {currentTab === 'home' 
                  ? 'Election articles with vulnerability scoring'
                  : `You have ${savedArticles.length} saved article${savedArticles.length !== 1 ? 's' : ''}`}
              </p>
            </div>

            {/* Articles List */}
            <div style={{
              display: 'flex',
              flexDirection: 'column',
              gap: '1.5rem'
            }}>
              {displayArticles.length === 0 ? (
                <div style={{
                  textAlign: 'center',
                  padding: '3rem 1rem',
                  color: '#94a3b8'
                }}>
                  <p style={{ fontSize: '1rem', margin: 0 }}>
                    {currentTab === 'home' ? 'No articles match your filters' : 'No saved articles yet'}
                  </p>
                </div>
              ) : (
                displayArticles.map((article) => (
                  <article
                    key={article.id}
                    onClick={() => setSelectedArticle(article)}
                    style={{
                      background: 'rgba(30, 41, 59, 0.8)',
                      border: '1px solid rgba(148, 163, 184, 0.2)',
                      borderRadius: '0.75rem',
                      padding: '1.75rem',
                      display: 'flex',
                      gap: '1.5rem',
                      transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
                      cursor: 'pointer'
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.background = 'rgba(30, 41, 59, 1)';
                      e.currentTarget.style.borderColor = 'rgba(148, 163, 184, 0.4)';
                      e.currentTarget.style.boxShadow = '0 10px 30px rgba(0, 0, 0, 0.3)';
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.background = 'rgba(30, 41, 59, 0.8)';
                      e.currentTarget.style.borderColor = 'rgba(148, 163, 184, 0.2)';
                      e.currentTarget.style.boxShadow = 'none';
                    }}
                  >
                    {/* Left Content */}
                    <div style={{
                      flex: 1,
                      minWidth: 0
                    }}>
                      <div style={{
                        display: 'flex',
                        alignItems: 'flex-start',
                        gap: '0.75rem',
                        marginBottom: '0.75rem'
                      }}>
                        <h2 style={{
                          fontSize: '1.3rem',
                          fontWeight: '700',
                          margin: 0,
                          color: '#f1f5f9',
                          lineHeight: '1.4',
                          flex: 1
                        }}>
                          {article.headline}
                        </h2>
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            toggleSave(article);
                          }}
                          style={{
                            background: 'none',
                            border: 'none',
                            cursor: 'pointer',
                            padding: '0.25rem',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            transition: 'all 0.2s ease'
                          }}
                          onMouseEnter={(e) => e.currentTarget.style.transform = 'scale(1.2)'}
                          onMouseLeave={(e) => e.currentTarget.style.transform = 'scale(1)'}
                        >
                          <Heart
                            size={20}
                            color="#ef4444"
                            fill={isSaved(article.id) ? '#ef4444' : 'none'}
                            style={{
                              transition: 'all 0.2s ease'
                            }}
                          />
                        </button>
                      </div>
                      <p style={{
                        fontSize: '0.95rem',
                        color: '#cbd5e1',
                        margin: '0',
                        lineHeight: '1.6',
                        whiteSpace: 'pre-wrap',
                        overflow: 'hidden',
                        textOverflow: 'ellipsis',
                        display: '-webkit-box',
                        WebkitLineClamp: 3,
                        WebkitBoxOrient: 'vertical'
                      }}>
                        {article.preview}...
                      </p>
                    </div>

                    {/* Right Score */}
                    <div style={{
                      display: 'flex',
                      flexDirection: 'column',
                      alignItems: 'center',
                      justifyContent: 'center',
                      minWidth: '120px',
                      gap: '0.5rem',
                      position: 'relative'
                    }}>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          downloadReport(article);
                        }}
                        style={{
                          position: 'absolute',
                          top: '0',
                          right: '0',
                          background: 'none',
                          border: 'none',
                          cursor: 'pointer',
                          padding: '0.25rem',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          transition: 'all 0.2s ease',
                          color: '#94a3b8'
                        }}
                        onMouseEnter={(e) => {
                          e.currentTarget.style.color = '#3b82f6';
                          e.currentTarget.style.transform = 'scale(1.2)';
                        }}
                        onMouseLeave={(e) => {
                          e.currentTarget.style.color = '#94a3b8';
                          e.currentTarget.style.transform = 'scale(1)';
                        }}
                      >
                        <Download size={18} />
                      </button>
                      <div style={{
                        fontSize: '2.5rem',
                        fontWeight: '900',
                        color: getScoreColor(article.score),
                        textShadow: `0 0 20px ${getScoreColor(article.score)}40`,
                        transition: 'all 0.3s ease',
                        lineHeight: '1'
                      }}>
                        {article.score}
                      </div>
                      <div style={{
                        fontSize: '0.75rem',
                        fontWeight: '700',
                        letterSpacing: '0.05em',
                        color: getScoreColor(article.score),
                        opacity: 0.8
                      }}>
                        {getScoreLabel(article.score)}
                      </div>
                      <div style={{
                        width: '100%',
                        height: '4px',
                        background: 'rgba(148, 163, 184, 0.2)',
                        borderRadius: '2px',
                        overflow: 'hidden',
                        marginTop: '0.5rem'
                      }}>
                        <div style={{
                          height: '100%',
                          width: `${article.score}%`,
                          background: getScoreColor(article.score),
                          borderRadius: '2px',
                          transition: 'width 0.4s ease',
                          boxShadow: `0 0 10px ${getScoreColor(article.score)}60`
                        }} />
                      </div>
                    </div>
                  </article>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ArticlesDashboard;