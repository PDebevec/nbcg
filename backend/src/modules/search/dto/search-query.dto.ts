import { IsBoolean, IsEnum, IsInt, IsOptional, IsString, Max, Min } from 'class-validator';
import { Transform, Type } from 'class-transformer';

export class SearchQueryDto {
  /** General search — fuzzy per-word AND across title, subtitle, authors, notes, filenames */
  @IsOptional()
  @IsString()
  q?: string;

  @IsOptional()
  @IsEnum(['all', 'records', 'drafts'])
  type?: 'all' | 'records' | 'drafts' = 'all';

  @IsOptional()
  @Type(() => Number)
  @IsInt()
  @Min(1)
  page?: number = 1;

  @IsOptional()
  @Type(() => Number)
  @IsInt()
  @Min(1)
  @Max(100)
  limit?: number = 20;

  // ── Text filters (fuzzy, operator AND — contribute to scoring) ──

  /** Title — fuzzy per-word AND on metadata.title */
  @IsOptional()
  @IsString()
  title?: string;

  /** Author — fuzzy per-word AND on familyName / firstName */
  @IsOptional()
  @IsString()
  author?: string;

  /** Full-text — searches inside extracted PDF text (nested, operator AND) */
  @IsOptional()
  @IsString()
  fullText?: string;

  // ── Exact filters (filter context — they do not affect scoring) ──
  // Every param from here to `createdBy` is read by an entry of FILTER_FIELDS
  // (filter-fields.ts), which also parses and validates its value. Each must be
  // declared here: the global ValidationPipe strips undeclared params silently.

  // ── Multi-select exact filters (comma-separated) ──

  /** Collection type codes (`0` not a collection, `1,3,4`), or one comparison: `>0` is every collection */
  @IsOptional()
  @IsString()
  collectionType?: string;

  /** Publisher — comma-separated, each matched as a phrase */
  @IsOptional()
  @IsString()
  publisher?: string;

  /** Language — comma-separated language name values (metadata.language.en) */
  @IsOptional()
  @IsString()
  language?: string;

  /** Material type — comma-separated type name values (metadata.materialType.en) */
  @IsOptional()
  @IsString()
  materialType?: string;

  // ── Range filters ──

  /** Publication year start (YYYY), inclusive */
  @IsOptional()
  @IsString()
  yearFrom?: string;

  /** Publication year end (YYYY), inclusive */
  @IsOptional()
  @IsString()
  yearTo?: string;

  /** Issue date (`metadata.issue.date`) from this year (YYYY), inclusive: a serial's issues by year */
  @IsOptional()
  @IsString()
  issueYearFrom?: string;

  /** Issue date to the end of this year (YYYY), inclusive */
  @IsOptional()
  @IsString()
  issueYearTo?: string;

  // ── Exact identifiers ──

  /** ISBN — with or without dashes */
  @IsOptional()
  @IsString()
  isbn?: string;

  /** ISSN — with or without dashes */
  @IsOptional()
  @IsString()
  issn?: string;

  @IsOptional()
  @IsString()
  cobissId?: string;

  /**
   * Exact filter on `createdByUserId`. A user id, not a name: the snapshot name
   * is frozen on purpose, so filtering by name would miss renamed users. Not
   * always a UUID (system imports use a sentinel id), hence plain IsString.
   */
  @IsOptional()
  @IsString()
  createdBy?: string;

  /**
   * `true` leaves out the issues of serials — every item whose parent has
   * `collectionType` 4. The serial itself still matches. For the public
   * catalogue, where a journal's hundreds of issues would bury everything else;
   * off by default, so the admin lists and pickers keep showing them.
   */
  @IsOptional()
  @Transform(({ value }) => value === true || value === 'true' || value === '1')
  @IsBoolean()
  excludeSerialIssues?: boolean;

  /**
   * `GET /search` only (not `/:id/children`): everything inside this collection,
   * at any depth. That is its children plus the children of every collection
   * below it that the caller can see. A collection the caller cannot see is
   * left out together with everything under it. A serial (`collectionType` 4)
   * is shown but its issues are not, unless the serial is this collection.
   * 404 when the caller cannot see the collection itself. While set,
   * `excludeSerialIssues` is ignored: the walk already decides about issues.
   */
  @IsOptional()
  @IsString()
  collection?: string;

  // ── Response shape ──

  /** Comma-separated field names to include in the response. If omitted, all fields are returned. `id` is always included. */
  @IsOptional()
  @IsString()
  fields?: string;

  /** `issueDate`: oldest issue first (`metadata.issue.date`) — the issues of a serial. */
  @IsOptional()
  @IsEnum(['relevance', 'newest', 'issueDate'])
  sort?: 'relevance' | 'newest' | 'issueDate' = 'relevance';
}
