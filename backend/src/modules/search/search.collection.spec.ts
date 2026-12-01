/**
 * `GET /search?collection=<id>` and the parent check on `/search/:id/children`,
 * run against a tiny in-memory index: the fake below evaluates the clause shapes
 * the service sends, so these tests check which items come back, not how the
 * query is spelled.
 */

jest.mock('../../../generated/prisma/enums', () => ({
  VisibilityStatus: { PUBLIC: 'PUBLIC', PRIVATE: 'PRIVATE', HIDDEN: 'HIDDEN' },
}));
jest.mock('../../core/opensearch/opensearch.service');
jest.mock('../../core/auth/resource-access.service');

import { InternalServerErrorException, NotFoundException } from '@nestjs/common';
import { SearchService } from './search.service';
import type { SearchQueryDto } from './dto/search-query.dto';
import type { Principal, VisibilityFilter } from '../../core/auth/principal.type';

interface Doc {
  id: string;
  index: 'records' | 'drafts';
  visibilityStatus: 'PUBLIC' | 'PRIVATE' | 'HIDDEN';
  collectionType: number;
  parents: string[];
}

const doc = (
  id: string,
  collectionType: number,
  parents: string[],
  visibilityStatus: Doc['visibilityStatus'] = 'PUBLIC',
  index: Doc['index'] = 'records',
): Doc => ({ id, index, visibilityStatus, collectionType, parents });

/**
 *   X (primary)
 *   ├─ C1 ── r1, C1a ── r2          visible all the way down
 *   ├─ H (PRIVATE) ── C2 ── r3      a reader cannot see H, so not C2 or r3 either
 *   ├─ shared                        child of H AND of C1: reachable through C1
 *   ├─ S (serial) ── i1, i2          issues are left out…
 *   │                └─ i2 is also linked straight to X, so it is shown
 *   ├─ D (draft) ── r4               a reader sees no drafts, so not r4
 *   ├─ r0
 *   └─ nc (not a collection) ── r5   only collections are followed
 *   HX (HIDDEN primary)
 */
const TREE: Doc[] = [
  doc('X', 1, []),
  doc('C1', 3, ['X']),
  doc('r1', 0, ['C1']),
  doc('C1a', 3, ['C1']),
  doc('r2', 0, ['C1a']),
  doc('H', 3, ['X'], 'PRIVATE'),
  doc('C2', 3, ['H']),
  doc('r3', 0, ['C2']),
  doc('shared', 0, ['H', 'C1']),
  doc('S', 4, ['X']),
  doc('i1', 0, ['S']),
  doc('i2', 0, ['S', 'X']),
  doc('D', 3, ['X'], 'PUBLIC', 'drafts'),
  doc('r4', 0, ['D']),
  doc('r0', 0, ['X']),
  doc('nc', 0, ['X']),
  doc('r5', 0, ['nc']),
  doc('HX', 1, [], 'HIDDEN'),
];

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function matches(clause: any, d: Doc): boolean {
  if ('match_all' in clause) return true;
  if ('ids' in clause) return clause.ids.values.includes(d.id);
  if ('bool' in clause) {
    const b = clause.bool;
    const all = [...(b.must ?? []), ...(b.filter ?? [])];
    if (!all.every((c: unknown) => matches(c, d))) return false;
    if ((b.must_not ?? []).some((c: unknown) => matches(c, d))) return false;
    if (b.should?.length) return b.should.some((c: unknown) => matches(c, d));
    return true;
  }
  const field = (path: string): unknown[] => {
    switch (path) {
      case 'parent_relations.parentId': return d.parents;
      case 'metadata.collectionType': return [d.collectionType];
      case 'visibilityStatus': return [d.visibilityStatus];
      case '_index': return [d.index];
      default: throw new Error(`fake index: unknown field ${path}`);
    }
  };
  if ('terms' in clause) {
    const [path, values] = Object.entries(clause.terms)[0] as [string, unknown[]];
    return field(path).some((v) => values.includes(v));
  }
  if ('term' in clause) {
    const [path, value] = Object.entries(clause.term)[0];
    return field(path).includes(value);
  }
  if ('range' in clause) {
    const [path, r] = Object.entries(clause.range)[0] as [string, Record<string, number>];
    return field(path).some((v) => {
      const n = v as number;
      return (r.gt === undefined || n > r.gt) && (r.gte === undefined || n >= r.gte)
        && (r.lt === undefined || n < r.lt) && (r.lte === undefined || n <= r.lte);
    });
  }
  throw new Error(`fake index: unknown clause ${JSON.stringify(clause)}`);
}

function fakeIndex(docs: Doc[]) {
  const search = jest.fn(async (indices: string[], body: any) => {
    const found = docs.filter((d) => indices.includes(d.index) && matches(body.query, d));
    return {
      hits: {
        total: { value: found.length },
        hits: found.slice(0, body.size ?? 10).map((d) => ({
          _id: d.id,
          _index: d.index,
          _score: 1,
          _source: { id: d.id, visibilityStatus: d.visibilityStatus, metadata: { collectionType: d.collectionType } },
        })),
      },
    };
  });
  return { search, getById: jest.fn() };
}

const ANONYMOUS: VisibilityFilter = { records: ['PUBLIC'], drafts: [] } as VisibilityFilter;
const STAFF: VisibilityFilter = {
  records: ['PUBLIC', 'PRIVATE', 'HIDDEN'],
  drafts: ['PUBLIC', 'PRIVATE', 'HIDDEN'],
} as VisibilityFilter;

const principal: Principal = {
  sub: 'u', username: 'u', displayName: 'U', scopes: new Set<string>(), isAnonymous: false,
};

function serviceFor(filter: VisibilityFilter, docs: Doc[] = TREE) {
  const opensearch = fakeIndex(docs);
  const access = { visibilityFilter: jest.fn(() => filter) };
  return { service: new SearchService(opensearch as any, access as any), opensearch };
}

async function idsInside(filter: VisibilityFilter, dto: Partial<SearchQueryDto>): Promise<string[]> {
  const { service } = serviceFor(filter);
  const result = await service.search({ limit: 100, ...dto } as SearchQueryDto, principal);
  return result.hits.map((h) => h.id).sort();
}

describe('SearchService – collection=<id>', () => {
  it('a reader: everything visible at any depth, nothing under a collection they cannot see, no serial issues', async () => {
    expect(await idsInside(ANONYMOUS, { collection: 'X' })).toEqual(
      ['C1', 'C1a', 'S', 'i2', 'nc', 'r0', 'r1', 'r2', 'shared'].sort(),
    );
  });

  it('staff: the private and draft subtrees too, still no serial issues and nothing under a non-collection', async () => {
    expect(await idsInside(STAFF, { collection: 'X' })).toEqual(
      ['C1', 'C1a', 'C2', 'D', 'H', 'S', 'i2', 'nc', 'r0', 'r1', 'r2', 'r3', 'r4', 'shared'].sort(),
    );
  });

  it('walks with the caller\'s whole visibility; `type` filters only the hits', async () => {
    // D is a draft: not a hit for type=records, but the record inside it is.
    const ids = await idsInside(STAFF, { collection: 'X', type: 'records' });
    expect(ids).toContain('r4');
    expect(ids).not.toContain('D');
  });

  it('inside a serial: its issues', async () => {
    expect(await idsInside(ANONYMOUS, { collection: 'S' })).toEqual(['i1', 'i2']);
  });

  it('ignores excludeSerialIssues while collection is set (it would hide a serial\'s own issues)', async () => {
    expect(await idsInside(ANONYMOUS, { collection: 'S', excludeSerialIssues: true })).toEqual(['i1', 'i2']);
  });

  it('an inner collection is a scope of its own', async () => {
    expect(await idsInside(ANONYMOUS, { collection: 'C1' })).toEqual(['C1a', 'r1', 'r2', 'shared']);
  });

  it('404 for a collection the caller cannot see, or one that does not exist', async () => {
    const { service } = serviceFor(ANONYMOUS);
    await expect(service.search({ collection: 'HX' } as SearchQueryDto, principal)).rejects.toBeInstanceOf(NotFoundException);
    await expect(service.search({ collection: 'H' } as SearchQueryDto, principal)).rejects.toBeInstanceOf(NotFoundException);
    await expect(service.search({ collection: 'nope' } as SearchQueryDto, principal)).rejects.toBeInstanceOf(NotFoundException);
    // Staff can see HX.
    expect(await idsInside(STAFF, { collection: 'HX' })).toEqual([]);
  });

  it('one query per nesting level, plus the root lookup and the search', async () => {
    const { service, opensearch } = serviceFor(ANONYMOUS);
    await service.search({ collection: 'X' } as SearchQueryDto, principal);
    // root, level 1 (C1), level 2 (C1a), level 3 (empty), the search itself
    expect(opensearch.search).toHaveBeenCalledTimes(5);
  });

  it('a blank collection param is no filter', async () => {
    const { service, opensearch } = serviceFor(ANONYMOUS);
    await service.search({ collection: '  ' } as SearchQueryDto, principal);
    expect(opensearch.search).toHaveBeenCalledTimes(1);
  });

  it('gives up past the depth cap instead of walking forever', async () => {
    const chain: Doc[] = [doc('L0', 1, [])];
    for (let i = 1; i <= 40; i++) chain.push(doc(`L${i}`, 3, [`L${i - 1}`]));
    const { service } = serviceFor(ANONYMOUS, chain);
    await expect(service.search({ collection: 'L0' } as SearchQueryDto, principal)).rejects.toBeInstanceOf(
      InternalServerErrorException,
    );
  });

  it('refuses a level too wide to fit one query instead of returning a truncated scope', async () => {
    const wide: Doc[] = [doc('W', 1, [])];
    for (let i = 0; i < 10000; i++) wide.push(doc(`w${i}`, 3, ['W']));
    const { service } = serviceFor(ANONYMOUS, wide);
    await expect(service.search({ collection: 'W' } as SearchQueryDto, principal)).rejects.toBeInstanceOf(
      InternalServerErrorException,
    );
  });
});

describe('SearchService – /search/:id/children', () => {
  it('lists the direct children of a visible collection', async () => {
    const { service } = serviceFor(ANONYMOUS);
    const result = await service.getChildren('C1', { limit: 100 } as SearchQueryDto, principal);
    expect(result.hits.map((h) => h.id).sort()).toEqual(['C1a', 'r1', 'shared']);
  });

  it('404 for a collection the caller cannot see, even though its children are public', async () => {
    const { service } = serviceFor(ANONYMOUS);
    await expect(service.getChildren('H', {} as SearchQueryDto, principal)).rejects.toBeInstanceOf(NotFoundException);
    await expect(service.getChildren('nope', {} as SearchQueryDto, principal)).rejects.toBeInstanceOf(NotFoundException);
  });

  it('staff still list the children of a private collection', async () => {
    const { service } = serviceFor(STAFF);
    const result = await service.getChildren('H', { limit: 100 } as SearchQueryDto, principal);
    expect(result.hits.map((h) => h.id).sort()).toEqual(['C2', 'shared']);
  });
});
