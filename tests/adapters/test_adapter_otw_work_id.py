import pytest

from fanficfare.adapters import getAdapter
from fanficfare.configurable import Configuration


def make_adapter(domain, path):
    config = Configuration(['base_otw', domain], 'EPUB', lightweight=True)
    return getAdapter(config, 'https://' + domain + path)


@pytest.mark.parametrize('domain,work_actions', [
    ('archiveofourown.org', '<li class="bychapter"><a href="/works/96294386/chapters/1">Chapter by Chapter</a></li>'),
    ('squidgeworld.org', ''),
])
def test_chapter_byline_does_not_replace_work_id(monkeypatch, domain, work_actions):
    adapter = make_adapter(domain, '/works/96294386')
    work_url = adapter.url
    chapter_urls = [work_url + '/chapters/1', work_url + '/chapters/2']
    responses = {
        work_url + '/navigate': '''
            <a href="/works/96294386/chapters/1">One</a><span class="datetime">(2026-Nov-20)</span>
            <a href="/works/96294386/chapters/2">Two</a><span class="datetime">(2026-Nov-21)</span>
        ''',
        work_url: '''
            <ul class="work navigation actions">''' + work_actions + '''</ul>
            <h2 class="title heading">Work title</h2>
            <h4 class="heading byline">
                <a rel="author" href="/users/kittenstroke/pseuds/bbirblea">bbirblea (kittenstroke)</a>
            </h4>
            <div id="chapter-1"></div><div id="chapter-2"></div>
        ''',
    }
    monkeypatch.setattr(adapter, 'get_request', responses.__getitem__)

    story = adapter.getStoryMetadataOnly()

    assert story.getMetadata('title') == 'Work title'
    assert story.getMetadata('storyId') == '96294386'
    assert [chapter['url'] for chapter in adapter.get_chapters()] == chapter_urls
    assert getAdapter(adapter.get_configuration(), story.getMetadata('storyUrl')).url == work_url


@pytest.mark.parametrize('share_path,expected_id', [
    ('/works/456/share', '456'),
    ('/works/123extra/share', '123'),
])
def test_only_numeric_share_work_id_replaces_existing_id(share_path, expected_id):
    adapter = make_adapter('archiveofourown.org', '/works/123')
    adapter.set_story_metadata(adapter.make_soup(f'''
        <li class="share"><a href="{share_path}">Share</a></li>
        <h2 class="title heading">Work title</h2>
    '''))
    assert adapter.story.getMetadata('storyId') == expected_id
    assert adapter.story.getMetadata('storyUrl') == 'https://archiveofourown.org/works/' + expected_id


def test_series_blurbs_set_work_urls():
    adapter = make_adapter('archiveofourown.org', '/works/123')
    series = adapter.get_series_from_page('https://archiveofourown.org/series/42', '''
        <div class="series-show"><h2 class="heading">Series title</h2></div>
        <dl class="series"><dd><dl class="stats"><dt>Complete:</dt><dd>Yes</dd></dl></dd></dl>
        <ul class="series">
            <li class="work"><h4 class="heading"><a href="/works/456">First work</a></h4></li>
            <li class="work"><h4 class="heading">
                <a href="/collections/example/works/789">Second work</a>
                by <a rel="author" href="/users/author/pseuds/pen-name">Author</a>
            </h4></li>
        </ul>
    ''')

    assert series['urllist'] == [
        'https://archiveofourown.org/works/456',
        'https://archiveofourown.org/works/789',
    ]
    assert [story['storyId'] for story in series['storydata']] == ['456', '789']
