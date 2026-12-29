# Check data and a clean Jekyll build without changing published files.
require "jekyll"
require "tmpdir"
require_relative "check_content"

ContentChecks.check
Dir.chdir(ContentChecks::ROOT) do
  abort "Asset validation failed" unless system("python3", "scripts/update_assets.py", "--check")
  Dir.mktmpdir("qirun-site-check-") do |destination|
    site = Jekyll::Site.new(Jekyll.configuration("destination" => destination, "quiet" => true))
    site.process

    publications = site.data.fetch("publications")
    page = File.read(File.join(destination, "publications/index.html"))
    publications.fetch("groups").each do |group|
      key = group.fetch("key")
      section = page[/<section [^>]*id="group-#{key}".*?<\/section>/m]
      papers = publications.fetch(key)
      if papers.empty?
        abort "Empty publication group shown: #{key}" if section
        next
      end
      expected = papers.partition { |paper| paper["pin_to_top"] }.flatten.map { |paper| paper["id"] }
      abort "Missing or misordered papers in #{key}" unless section && section.scan(/id="paper-([^"]+)"/).flatten == expected
    end

    projects = File.read(File.join(destination, "projects/index.html"))
    site.data.fetch("projects").each do |group|
      next unless group["kind"] == "tools"

      group.fetch("items").each do |item|
        repo = item.fetch("repository")
        [repo, repo + item.fetch("setup")].each do |url|
          abort "Missing project link: #{url}" unless projects.include?(%Q(href="#{url}"))
        end
        icon = item["icon"]
        abort "Missing project icon: #{icon}" if icon && !projects.include?(%Q(src="#{icon}"))
      end
    end

    abort "Rendered site checks failed" unless system("python3", "scripts/check_rendered_site.py", destination)
  end
end
