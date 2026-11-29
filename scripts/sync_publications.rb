# Generate citation configuration and page entry points from the publication list.
require "yaml"
require "json"
require "fileutils"

module PublicationFiles
  ROOT = File.expand_path("..", __dir__)

  def self.expected(root)
    publications = YAML.load_file(File.join(root, "_data/publications.yml"))
    papers = %w[conference journal preprints].flat_map { |key| publications[key] || [] }
    ids = papers.map { |paper| paper["id"] }
    unless ids.all? { |id| id.is_a?(String) && id.match?(/\A[a-z0-9]+(?:-[a-z0-9]+)*\z/) } && ids.uniq == ids
      raise "Publication IDs must be unique, nonempty URL-safe strings"
    end
    unless papers.all? { |paper| paper["title"].is_a?(String) && !paper["title"].strip.empty? }
      raise "Every publication needs a title"
    end

    config_path = "_data/citation_sources.json"
    config = JSON.parse(File.read(File.join(root, config_path)))
    config["papers"] = papers.map { |paper| paper.slice("id", "title") }
    files = { config_path => JSON.pretty_generate(config) + "\n" }
    papers.each do |paper|
      metadata = {
        "layout" => "citation-paper",
        "title" => "Citations · #{paper['title']}",
        "paper_id" => paper["id"],
        "permalink" => "/citations/#{paper['id']}/",
        "description" => "Citing papers for #{paper['title']}."
      }
      fields = metadata.map { |key, value| "#{key}: #{JSON.generate(value)}" }
      files["citations/#{paper['id']}.html"] = "---\n#{fields.join("\n")}\n---\n"
    end
    files
  end

  def self.sync(root = ROOT, check: false)
    changed = expected(root).reject do |relative, content|
      path = File.join(root, relative)
      File.file?(path) && File.read(path) == content
    end
    if check && !changed.empty?
      raise "Stale publication files: #{changed.keys.join(', ')}. Run bundle exec ruby scripts/sync_publications.rb"
    end
    changed.each do |relative, content|
      path = File.join(root, relative)
      FileUtils.mkdir_p(File.dirname(path))
      temporary = "#{path}.tmp"
      begin
        File.write(temporary, content)
        File.rename(temporary, path)
      ensure
        File.delete(temporary) if File.exist?(temporary)
      end
    end
    changed.keys
  end
end

if $PROGRAM_NAME == __FILE__
  begin
    raise "Usage: ruby scripts/sync_publications.rb [--check]" unless ARGV.empty? || ARGV == ["--check"]
    changed = PublicationFiles.sync(check: ARGV == ["--check"])
    puts(changed.empty? ? "Publication files are synchronized." : "Synchronized #{changed.length} publication files.")
  rescue StandardError => error
    abort error.message
  end
end
