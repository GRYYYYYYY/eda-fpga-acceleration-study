include RBA
def stage(name)
  start = Process.clock_gettime(Process::CLOCK_MONOTONIC)
  v = yield
  puts "STAGE #{name} #{((Process.clock_gettime(Process::CLOCK_MONOTONIC)-start)*1e6).round}"
  v
end
ly=Layout.new
if ENV['ACTION']=='create'
  ly.dbu=1.0/Integer(ENV.fetch('DBU'))
  c=ly.create_cell("ROUTES")
  stage('parse_pack') do
    File.foreach(ENV.fetch('BOXES')) do |line|
      net,layer,x,y,u,v=line.split.map(&:to_i)
      c.shapes(ly.layer(layer,0)).insert(Box.new(x,y,u,v))
    end
  end
  stage('write_gds') {ly.write(ENV.fetch('GDS'))}
else
  stage('read_gds') {ly.read(ENV.fetch('GDS'))}
  regs=stage('index_input') {ly.layer_indices.map {|l| Region.new(ly.top_cell.begin_shapes_rec(l))}}
  puts "OBJECTS #{regs.map(&:size).sum}"
  regs=stage('merge') {regs.map(&:merged)}
  width=stage('width') {regs.map {|r| r.width_check(Integer(ENV.fetch('GAP')))}}
  space=stage('space') {regs.map {|r| r.space_check(Integer(ENV.fetch('GAP')))}}
  stage('output') do
    File.open("violations.txt","w") do |f|
      [width,space].each_with_index {|group,k| group.each_with_index {|eps,i| eps.each {|ep| f.puts "#{k} #{i} #{ep}"}}}
    end
  end
  puts "PAIRS width=#{width.map(&:size).sum} space=#{space.map(&:size).sum}"
end
