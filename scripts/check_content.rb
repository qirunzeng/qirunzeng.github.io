# Validate repository data before templates can silently drop invalid references.
require "yaml"

module ContentChecks
  ROOT = File.expand_path("..", __dir__)

  def self.check(root = ROOT)
    publications = YAML.load_file(File.join(root, "_data/publications.yml"))
    home = YAML.load_file(File.join(root, "index.md"))
    news = YAML.load_file(File.join(root, "_data/news.yml"))
    projects = YAML.load_file(File.join(root, "_data/projects.yml"))
    groups = publications.fetch("groups").map { |group| group.fetch("key") }
    papers = groups.flat_map { |key| publications.fetch(key) }
    ids = papers.map { |paper| paper.fetch("id") }
    errors = []
    errors << "Missing or duplicate publication group" unless groups.sort == %w[conference journal preprints]
    errors << "Publication IDs must be nonempty URL-safe strings" unless ids.all? { |id| id.is_a?(String) && id.match?(/\A[a-z0-9]+(?:-[a-z0-9]+)*\z/) }
    errors << "Duplicate publication IDs" unless ids.uniq == ids
    selected = home.fetch("selected_publications")
    errors << "Duplicate selected publication IDs" unless selected.uniq == selected
    references = selected.dup
    news.each do |item|
      %w[text home_text].each do |field|
        next if field == "home_text" && !item.key?(field)
        value = item[field]
        unless value.is_a?(String)
          errors << "News #{field} must be a string"
          next
        end
        references.concat(value.scan(/\[paper:([^\]]+)\]/).flatten)
      end
    end
    references.uniq.each { |id| errors << "Unknown publication reference: #{id}" unless ids.include?(id) }
    papers.each do |paper|
      errors << "Missing title or URL for #{paper['id']}" if paper["title"].to_s.empty? || paper["url"].to_s.empty?
      errors << "No author marked me for #{paper['id']}" unless paper.fetch("authors").any? { |author| author["me"] }
    end
    projects.each do |group|
      group.fetch("items").each do |item|
        repository = item["repository"]
        if group["kind"] == "code"
          id = item.fetch("paper_id")
          paper = papers.find { |entry| entry["id"] == id }
          links = paper&.fetch("links", []) || []
          errors << "Missing paper or venue for project: #{id}" unless links.any? { |link| link["paper"] && link["label"] }
          repository = links.find { |link| link["label"] == "Code" }&.fetch("url", nil)
        end
        unless repository.to_s.match?(%r{\Ahttps://github\.com/qirunzeng/[^/?#]+\z})
          errors << "Missing or external project repository: #{item['name']}"
        end
      end
    end
    abort(errors.join("\n")) unless errors.empty?
    puts "Content checks passed: #{papers.length} papers and all references validated."
  end
end

ContentChecks.check if $PROGRAM_NAME == __FILE__
