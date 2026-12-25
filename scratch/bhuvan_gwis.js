	OpenLayers.ProxyHost = "/cgi-bin/proxy.cgi?url=";
	OpenLayers.IMAGE_RELOAD_ATTEMPTS = 5;
	
	var vectorLayer = new OpenLayers.Layer.Vector("Simple Geometry", {
		style: layer_style,
		renderers: renderer
	}),
	renderer = OpenLayers.Util.getParameters(window.location.href).renderer,
	renderer = renderer ? [renderer] : OpenLayers.Layer.Vector.prototype.renderers,
	layer_style = OpenLayers.Util.extend({},OpenLayers.Feature.Vector.style["default"]);
	layer_style.fillOpacity = 0.2;
	layer_style.graphicOpacity = 1;
	var map, popups = {}, dummylayer,IRSlayer,basemap,admin_grouped,redifflayer,kmllayer,terrainlayer,waterbodies_grouped ,wmsinfo=0,transportnetwork,kmlid=2,watershed_grouped; 
	var wmtscontrol,json_url;
	var drawid='test';//tokeep record of which one is selected
	var modify; //To Edit/Modify the draw
	var redostack; //for undo/redo of the draw feature
	var click,clickflag = 0;
	var pointLayer=0,oClick,rClick;//rclick
	var kml_all = [],popupControl=null;


	function init()
	{
		var extent = new OpenLayers.Bounds( 60, 5, 100, 40);
		
		map = new OpenLayers.Map('map', {
			tileManager:null,
			resolutions: [0.0439453125, 0.010986328125, 0.00274658203125, 0.0006866455078125, 0.00034332275390625, 0.000171661376953125, 0.0000858306884765625, 0.00004291534423828125, 0.000021457672119140625, 0.000010728836059570312, 0.000005364418029785156],
			numZoomLevels: 11,
			maxResolution: 0.0439453125,
			resolution:0.0439453125,					
			restrictedExtent: extent,
			controls: [                                 								    
				new OpenLayers.Control.StatusBar(),
				new OpenLayers.Control.ScaleBar(),
				new OpenLayers.Control.Attribution()								 
			]                    
        });

		if(cflag)
		{			 
			map.addControl( new OpenLayers.Control.PanZoomBar());
			map.addControl(new OpenLayers.Control.Navigation({dragPanOptions:{enableKinetic:true}}));
		}
		
		mflag=1;
		dummylayer= new OpenLayers.Layer("base__worl2", {isBaseLayer: true,'displayInLayerSwitcher': false} );  
		IRSlayer = new OpenLayers.Layer.TileCache("IRSImagery","https://bhuvan-ras2.nrsc.gov.in/cachebcg/","bhuvan_img",{
						serverResolutions: [0.703125, 0.3515625, 0.17578125, 0.087890625, 0.0439453125, 0.02197265625, 0.010986328125, 0.0054931640625, 0.00274658203125, 0.001373291015625, 0.0006866455078125, 0.00034332275390625, 0.000171661376953125,   0.0000858306884765625, 0.00004291534423828125, 0.000021457672119140625, 0.000010728836059570,0.000005364418029785],isBaseLayer: false,visibility:false,attribution: "Indian Remote Sensing Satellites",transitionEffect: "resize",'buffer':0,format:"image/jpeg"
					} );	
		basemap = new OpenLayers.Layer.WMS("basemap", "https://bhuvan-vec1.nrsc.gov.in/bhuvan/gwc/service/wms/", 
						{layers: "india3"}, {isBaseLayer: false,visibility:true, format:"image/jpeg"});
		admin_grouped = new OpenLayers.Layer.WMS("admin_grouped", "https://bhuvan-vec1.nrsc.gov.in/bhuvan/gwc/service/wms/", 
							{layers: "basemap:admin_group", transparent: true},{transitionEffect:null,visibility:false});
		transportnetwork = new OpenLayers.Layer.WMS("bhuvantransportnetwork", "https://bhuvan-vec1.nrsc.gov.in/bhuvan/gwc/service/wms/", 
							{layers: "sisdp_base:sisdpbase_nhcountry", transparent: true},{transitionEffect:null,visibility:false});
		redifflayer = new OpenLayers.Layer.WMS("Roadmap via Rediff", "https://immaps.rediff.com/wms", 
						  {layers: "overlay_en_1.0.0",transparent: true	},{visibility:false});		
		terrainlayer = new OpenLayers.Layer.WMS("terrain", "https://bhuvan-ras2.nrsc.gov.in/mapcache",  {layers: "ace2dem",transparent: true},{visibility:false} );	
		waterbodies_grouped = new OpenLayers.Layer.WMS("waterbodies_grouped", "https://bhuvan-vec1.nrsc.gov.in/bhuvan/gwc/service/wms/", 
							{layers: "basemap:waterbody_DEM", transparent: true},{transitionEffect:null,visibility:false});
		watershed_grouped = new OpenLayers.Layer.WMS("watershed_grouped", "https://bhuvan-vec1.nrsc.gov.in/bhuvan/wms/", 
							{layers: "cite:bhuvan_watershed", transparent: true},{minScale:108410.0, maxScale:54070.0,transitionEffect:null,visibility:false});		

		map.addLayer(dummylayer);	
		map.addLayer(terrainlayer);
		map.addLayer(IRSlayer);
		map.addLayer(basemap);	
		map.addLayer(admin_grouped);	
		map.addLayer(transportnetwork);		
		map.addLayer(redifflayer);	
		map.addLayer(waterbodies_grouped);	
		map.addLayer(watershed_grouped);	
		
		//getLGEOMFeatures();
		
		AddLayer('vector:city_hq','base_town',0);	
		userlyrinfo = new OpenLayers.Control.WMSGetFeatureInfo({
				url: 'https://bhuvan-gp1.nrsc.gov.in/bhuvan/shapefile/wms', 
				title: 'Identify features by clicking',
				queryVisible: true,
				eventListeners: {
					getfeatureinfo: function(evt) {
					
						var popupId = evt.xy.x + "," + evt.xy.y;					
						var text;
					var match = evt.text.match(/<body[^>]*>([\s\States]*)<\/body>/);				
					if (match && !match[1].match(/^\s*$/)) {
						text = match[1];					
					var popup = popups[popupId];
					if (!popup || !popup.map) {
						popup = new OpenLayers.Popup.FramedCloud(popupId, map.getLonLatFromPixel(evt.xy), null, evt.text, null, true, function (evt) {
							delete popups[this.id];
							this.hide();
							OpenLayers.Event.stop(evt);
						});
						popups[popupId] = popup;
						map.addPopup(popup, true);
					}
					
					popup.setContentHTML(popup.contentHTML);
					popup.show();
					}
					
					}
				}
			});
			map.addControl(userlyrinfo);
		
			wmsinfo = new OpenLayers.Control.WMSGetFeatureInfo({
		
						layers:[basemap],
						url:'https://bhuvan-vec1.nrsc.gov.in/bhuvan/wms/',
						layerUrls:['https://bhuvan-vec1.nrsc.gov.in/bhuvan/gwc/service/wms/'],	
						//maxFeatures:1,		
						title: 'Identify features by clicking',			
						queryVisible: true,
						//drillDown: true,
						//layers: null,
						eventListeners: {			
							getfeatureinfo: function(evt)
							{
								var text;     
							
								var match = evt.text.match(/<body[^>]*>([\s\States]*)<\/body>/);				
								if (match && !match[1].match(/^\s*$/))
								{
							
									text = match[1];                               
									text= $.trim(text);							
									var url='apptools/Administrative_Layers/census.php?vcod='+text;							
									load_video('#census',url,'village','505','150');
								}                  
							
							}
						}
		 });	
		 map.addControl(wmsinfo); 
		 
		 var Rule = new OpenLayers.Rule({
					filter: new OpenLayers.Filter.Comparison({
						type: OpenLayers.Filter.Comparison.GREATER_THAN,
						property: "count",
						value: 1
					}),
					symbolizer: {
						fillColor: "#8087ff",
						fillOpacity: 1,           
						strokeColor: '#2b2f76',                   
						strokeOpacity:1,                    
						strokeWidth: 2,
						pointRadius:"${radius}",
						label: "${count}",
						labelOutlineWidth: 1,
						fontColor: "#ffffff",
						fontOpacity: 0.8,
						fontSize: "12px"
					}
				});			
		var stylephoto = new OpenLayers.Style(null, {
					rules: [Rule],
					 context: {                       
							radius: function(feature) {
								var pix = 10;
								if(feature.cluster) {
								  var count=feature.attributes.count;							 
								  pix=  2*(Math.log(count))+8;
								}
								return pix;
							}
						}
				});
		 kml_all[0]= new OpenLayers.Layer.Vector('photos', {
					'displayInLayerSwitcher':false,
					visibility:false,
					projection: map.displayProjection,               
					strategies: [new OpenLayers.Strategy.Fixed(),new OpenLayers.Strategy.Cluster({distance: 45,threshold:5 })],
					styleMap:  new OpenLayers.StyleMap(stylephoto),
					protocol: new OpenLayers.Protocol.HTTP({
						url: '/2dresources/lulc502/kml/bihar_all.kml',
						format: new OpenLayers.Format.KML({
							extractStyles: true,
							extractAttributes: true
						})
					})
		  }); 
		map.addLayer(kml_all[0]);	
		map.addLayer(vectorLayer);
		kml_all.push(vectorLayer);
		var stylepoi = new OpenLayers.Style({
					externalGraphic: "${getGraphic}",graphicHeight: 16,
									graphicWidth:16
					} , {
						context: {
								getGraphic: function(feature) {          
									if(feature.attributes.categoryid)
									   return "img/3d/"+feature.attributes.categoryid+".png";
									else 
									return "img/marker.png"; 
								}
						}}
					);
		var selectstylepoi = new OpenLayers.Style({
							externalGraphic: "${getGraphic}",graphicHeight: 24,
							graphicWidth:24
							} , {
							context: {
							  getGraphic: function(feature) {
								  if(feature.attributes.categoryid)
										return "img/3d/"+feature.attributes.categoryid+".png";
								else 
								 return "img/marker.png"; 
							  }
							}}
					);		
		var sql='12 12,12 12,12 12,12 12,12 12';		
        var json_url=encodeURI("/2dresources/user_content/portalviewernew.php?sql="+sql+"&category=''&zoom="+map.getZoom()+"&username="+bhuvanusername);	
		
		
		var vector_format = new OpenLayers.Format.GeoJSON({});
			var vector_protocol = new OpenLayers.Protocol.HTTP({
				url: json_url,
				format: vector_format
			});			
			var vector_strategies = [new OpenLayers.Strategy.Fixed()];                      
             kml_all[2] = new OpenLayers.Layer.Vector('Point Data',
			{
				protocol: vector_protocol,	
				strategies: vector_strategies,
				styleMap: new OpenLayers.StyleMap({
                      "default": stylepoi,
                    "select": selectstylepoi
                }),
				visibility:false
				
			});			
			map.addLayer(kml_all[2]);
			
			addselectcontrol();	
			vectorLayer.events.on({
						"featureselected": onFeatureSelect1,
						"featureunselected": onFeatureUnselect1
					});	
			kml_all[0].events.on({
						"featureselected": onFeaturephotoSelect,
						"featureunselected": onFeatureUnselect
					});
			kml_all[2].events.on({
						"featureselected": onFeatureSelectR,
						"featureunselected": onFeatureUnselect
					});
				
		map.events.register( "moveend", map, moveChanged );
        userlyrinfo.activate();  			   
		var style = new OpenLayers.Style();    
		var styleMap = new OpenLayers.StyleMap({"default": style});
		measureControls = {
		line: new OpenLayers.Control.Measure(OpenLayers.Handler.Path, {
			persist: true,
			handlerOptions: {
				layerOptions: {
					styleMap: styleMap
				}
			},
			eventListeners: {
				activate: function () {
					beginmeasure(1);
				},
				deactivate: function () {
					endmeasure();
				}
			}
		}),
		polygon: new OpenLayers.Control.Measure(OpenLayers.Handler.Polygon, {
			persist: true,
			handlerOptions: {
				layerOptions: {
					styleMap: styleMap
				}
			},
			eventListeners: {
				activate: function () {
					beginmeasure(2);
				},
				deactivate: function () {
					endmeasure();
				}
			}
		})
	};
    for (var key in measureControls) {
        var control = measureControls[key];
        control.events.on({
            "measure": handleMeasurements,
            "measurepartial": handleMeasurements
        });
        map.addControl(control);
    }		
	var mapdisplay = setDisplay();	
	if(mapdisplay == "NOARGS")
		map.setCenter(new OpenLayers.LonLat(81.6, 22.5), 0);
	else if(mapdisplay == "FALSE")
	{	
			alert("Invalid Argument List in the URL");
	}
	
	modify=new OpenLayers.Control.ModifyFeature(vectorLayer);
	map.addControl(modify);	
	click = new OpenLayers.Control.Click2();
	map.addControl(click);	
	map.div.oncontextmenu=function nocontexMenu(evt){
		return false;}
		
	var ov = new OpenLayers.Layer.WMS("overview",    "https://bhuvan-vec1.nrsc.gov.in/bhuvan/gwc/service/wms/", {
		layers: "india3"
	});	
	var options = 
	{   
		autoPan: true,
        layers: [ov],
		mapOptions:{maxResolution:0.087896025,numZoomLevels: 6,restrictedExtent: extent}		
		
    };	
    var ovControl = new OpenLayers.Control.OverviewMap(options);
	ovControl.size=new OpenLayers.Size(360,240);	
    map.addControl(ovControl);    
	 
	  //rightclick
	 rClick = new OpenLayers.Control.Click({
	eventMethods: {
		rightclick: function (e) {
		rightpop(e);
		},
		click: function (e) {
		if(document.getElementById("rightpop"))
		rclosepopup();
		}
		}});
		oClick = new OpenLayers.Control.Click({
	eventMethods: {
		rightclick: function () {		
			map.events.unregister("click", map, myfunc);
			map.events.unregister("click", map, myfunc1);
			map.events.unregister("click", map, myfunc2);			
			document.getElementById('map').style.cursor='default';			
			this.deactivate();			
			var x=document.getElementById('startPageFrame');
			    x=(x.contentWindow||x.contentDocument);
			if(x.document)
			{  
			if(x.document.getElementById(drawid))
				x.document.getElementById(drawid).border='0';			
				removefeature();			
				removeimages();		
			}
			else {alert('Problem');}
			modify.deactivate();
			popupControl.activate();
			//wmsinfo.activate();
			//rClick.activate();
			
		}
	}
});
	
map.addControl(oClick);	
map.addControl(rClick);	
//rClick.activate();	
//right click ends
	 
 map.addControl(new OpenLayers.Control.LoadingPanel());	

 
};
function setDisplay()
{

		var path = location.href;
        var data = new Array();
		var flag = "FALSE";
        data = path.split('?');		
		if (data.length == 1)
		{
			return "NOARGS";
		}
		else if (data.length > 1 && (data[1].search('l') != -1)	&& (data[1].search('b') != -1) && (data[1].search('r') != -1) && (data[1].search('t') != -1))
		{
			flag = setZoom();
		}
		else if(data.length > 1 && (data[1].search(',') != -1) && ((data[1].split(',')).length == 3))
		{		
			
			flag = setCent();
		}
		else if(data.length > 1 && (data[1].search('toolid') != -1))
		{
		flag="NOARGS";
		services("apptools/Ocean_services/pfz.php",1);
		}
		return flag;
}

function setZoom()
{
		var url = window.location.href;
		uparts = url.split("?");		
		var query = uparts[1]; 
		var vars = query.split("&");
		var l,b,r,t;		
		try
		{
			var value = "";
			for (i=0;i<5;i++)
			{
				var parts = vars[i].split("=");
		
				if (parts[0] == 'l' && i == 0)
					l = parts[1];
				else if (parts[0] == 'b' && i == 1)
					b = parts[1];
				else if (parts[0] == 'r' && i == 2)
					r = parts[1];
				else if (parts[0] == 't' && i == 3)
					t = parts[1];
				else if (parts[0] == "val" && i == 4)
					place = parts[1];
				else
					return "FALSE";
			}
			setbaselayer(place);
			var bounds = new OpenLayers.Bounds(l,b,r,t);
			map.zoomToExtent(bounds, true);
			return "BOUNDS";
		}
		catch(e)
		{
			alert(e);
			return "FALSE";
		}
}

function setCent()
{
		
try {
			var path = location.href;
			var data = new Array();
			data = path.split('?');
			var data1 = data[1];
			var data2 = data1.split(',');	
			var level;			
			if (data2[0] <= 102 && data2[0] >= 66 && data2[1] <= 40 && data2[0] >= 6  ){		
			if (data2[2] <= 6691115.68) {
				level = 0;
				}
			if (data2[2] <= 5097806.68) {
				level = 1;
			
			}
			if (data2[2] <= 3504497.68) {
				level = 2;
			
			}
			if (data2[2] <= 1911188.68) {
				level = 3;
				
			}
			if (data2[2] <= 317879) {
				level = 4;
				
			}
			if (data2[2] <= 248595.25) {
				level = 5;
				
			}
			if (data2[2] <= 179312.25) {
				level = 6;
			
			}
			if (data2[2] <= 110029.25) {
				level = 7;
		
			}
			if (data2[2] <= 40746) {
				level = 8;
				
			}
			if (data2[2] <= 3500.573318) {
				level = 9;
				
			}				
			map.setCenter(new OpenLayers.LonLat(data2[0], data2[1]), level);			
			}
			else 			
				map.setCenter(new OpenLayers.LonLat(81.6, 22.5), 0);		
			return "CENTRE";
		} 
		
		catch (e)
		{
		
			map.setCenter(new OpenLayers.LonLat(81.6, 22.5), 0);
			return "CENTRE1";
		}
	}
//send mail
function sendMail()
{
        var place = "place";        
        var bstr = getBounds();        
        var url = window.location.href;
		
        var newurl = null;
        if(url.charAt(url.length-1) == '#')
            newurl = url.slice(0,url.length-1);
        else
            newurl = url;   	
        newurl=newurl.split('?');
        newurl=newurl[0];        	
        var maillink  = newurl+"?"+bstr+"&val="+place;
        var subj = "Hi%0D%0A%0AI want to share this new service on Bhuvan-2D with you.%0D%0AFollow the following link:%0D%0A%0A";
        var mailto_link="mailto:?subject=Bhuvan-2D%20Share this Link&body="+subj+""+escape(maillink)+"%0D%0A%0AThanks";
        try
        {
            win = window.open(mailto_link,'emailWindow');
            if(win && win.open && !win.closed)
            win.close();
        }
        catch(e)
        {
            alert("No Mail Client");
        }
 }
function getBounds()
{
		var bl = new Array();		
		var bounds = new OpenLayers.Bounds();
		bounds = map.getExtent();
		bl = bounds.toArray(); 
		var bstr =	"l="+bl[0]+"&b="+bl[1]+"&r="+bl[2]+"&t="+bl[3];
		return bstr;
}
//end 
//embedbblae html
function sendlink() {		
	 
	 var bstr = getBounds();	
	 var link1= $("#link").dialog({
        autoOpen: false,
        resizable: false,
        width: 725,
        close: function () {  },
        zIndex: 3000
    });
    link1.dialog("open");	
	var place = $('input[name=radio1]:checked','#radio').val();	
    var maillink = "src=https://bhuvan.nrsc.gov.in/map/bhuvan/embed.html?" + bstr + "&val=" + place;
	var subj="<iframe width='500' height='400' frameborder='0' scrolling='no' marginwidth='0'";
	var help=subj+maillink+">"+"</iframe>";
	$("span.des", link1).text(help);
}
//end
//Language switch
function s2d(a) {
	a == 1 && (m = "bhuvan2d-hi.php?");
	a == 0 && (m = "bhuvan2d.php?");
	a == 2 && (m = "bhuvan2d-ta.php?");
	a == 3 && (m = "bhuvan2d-te.php?");
	//window.location = m + getBounds() + "&val=place";
	var place = $('input[name=radio1]:checked','#radio').val();	
	window.location = m + getBounds() + "&val="+place;
}
//end
//Start of Measure
var measureControls,measureflag=0,measure=null,measureDialog;
function handleMeasurements(event) {

    var geometry = event.geometry;
    var units = event.units;
    var order = event.order;
    var measure = event.measure;
	$("span.value1", measureDialog).text(measure.toFixed(3))   
    $("span.units", measureDialog).text(units);
    if (order == 2) $("sup", this.measureDialog).show();
}
function toggleControl(element) { 
	 if(measureflag == 1)
	 	measure.deactivate();
	 measure=measureControls[element.id];
	 measure.activate();	
	 measureflag = 1;	
}
function endmeasure() {
    if (measureDialog) measureDialog.dialog("close");
}
function beginmeasure(order) {
    measureDialog = $("<div><span class='description'></span>: <b><span class ='value1'></span></b> <span class='units'></span><sup>2</sup><br><b>Help Tip</b><br>Click on Map to add the vertices. Doubleclick to end the Measurement.<br>Close this box to quit the Measurement</div>").dialog({
        autoOpen: false,
        resizable: false,
        width: 305,
		position:[685,60],		
		show:"slide" ,		
        close: function () {			
            AddNav();			
        },
        zIndex: 3000
    });
    $("sup", this.measureDialog).hide();
    if (order == 1) {
        measureDialog.dialog("option", "title", MD);
        $("span.description", measureDialog).text(TD);
    } else {
        measureDialog.dialog("option", "title", MA);
        $("span.description", measureDialog).text(TA);
    }
	$("span.value1", measureDialog).text(0.000);  
    measureDialog.dialog("open");
}
function AddNav() {		
	if(measureflag == 1)
    {   measure.deactivate();
	    measureflag = 0;
	}	
}
//end of measure



function zoom_to_layer(lon1,lat1,lon2,lat2)
{

var bounds = new OpenLayers.Bounds(lon1,lat1,lon2,lat2);
map.zoomToExtent(bounds, true);
}
function zoom_in(lon, lat, zlevel) {
	map.setCenter(new OpenLayers.LonLat(lon, lat), zlevel);
}
function loadkml(displayname, layerurl) {	
var kmllayer = new OpenLayers.Layer.Vector(displayname, {
				'displayInLayerSwitcher':false,
                projection: map.displayProjection,
                strategies: [new OpenLayers.Strategy.Fixed()],
                protocol: new OpenLayers.Protocol.HTTP({
                    url: layerurl,
                    format: new OpenLayers.Format.KML({
                        extractStyles: true,
                        extractAttributes: true
                    })
                })
      });	
	 
	map.addLayer(kmllayer);
	popupControl.deactivate();		
	addselectcontrol();	       
    kmllayer.events.on({
                "featureselected": onFeatureSelect,
                "featureunselected": onFeatureUnselect
            });	
}
function onFeaturephotoSelect(event) {
	var feature = event.feature, Point = feature.geometry.getBounds().getCenterLonLat(),contents='';
	var map_id=1;
	if (feature.cluster) {

	  contents += "There are multiple records at this location<br><div align='center'><a href='javascript:increase_zoom(" +Point.lon + "," + Point.lat +")'>Zoom-In</a></div>";
	
	}
	else
	{	  
		contents += "<div style='font-size:.8em'>" + feature.attributes.description + "</div>";
	}
	var popup = new OpenLayers.Popup.FramedCloud("chicken", Point, new OpenLayers.Size(100, 100), contents, null, !0);
	feature.popup = popup;
	map.addPopup(popup)
}
function increase_zoom(lon, lat){
var zoom=map.getZoom()
if(zoom==11)
  zoom=zoom+1;    
else
 zoom=zoom+2;
	map.setCenter(new OpenLayers.LonLat(lon, lat), zoom);
	 for (var i = 0; i < map.popups.length; i++) {
            map.removePopup(map.popups[i]);
        }

}
function setHTML(response) {
	var popup_info = "<font size=2><b>" + response.responseText + "</font></font>";
	popup != null && (popup.destroy(), popup = null);
	var popup = new OpenLayers.Popup.FramedCloud("chicken", mouseLoc, new OpenLayers.Size(250, 120), popup_info, null, !0);
	map.addPopup(popup);
	popup.events.register("click", map, popupDestroy);
}
//need to check
function removelayer(layername,flag) {	
	var b=map.layers,length=b.length;
	for(i=length-1;i>0;i--)
	{
	      if(b[i].name == layername)
		  {	   
				map.removeLayer(b[i]);
				if(flag){			
					popupControl.deactivate();		
					addselectcontrol();
				}
				break;
		}
	}  
	
}
function remove(layername,flag) {
	var b=map.layers,length=b.length;
	for(i=length-1;i>0;i--)
		  b[i].name.split("_")[0] == layername && map.removeLayer(b[i]);
	if(flag){			
					popupControl.deactivate();		
					addselectcontrol();
				}
}
	//end	

function load_video(name,video,tit,w,h) {

    $(function() {
        $(name).dialog({
	        autoOpen: false,
			resizable: false,
	        width: w,
	        height: h,
			position: [300,125],
			close: function () {  },
			zIndex: 3000,
	        title: tit
		  });
          $(name).load(video.replace(/ /g,"%20")).dialog('open');
           
    });
}
//end
//Draw

var lonlat, prevpoint, pointList=[], style_green, lineFeature, polygonFeature, fid, feature_no = 0,
feature_vertices;

function point_add(id) {
	removefeature();
	removeimages(); 
	fid =id;
	pointList = [];
	map.events.register("click", map, myfunc);
	map.events.unregister("click", map, myfunc1);
	map.events.unregister("click", map, myfunc2)
}
function polygon_add(id, cv) {
	style_green = {
		strokeColor: "#" + cv,
		fillColor: "#FFFFFF",
		fillOpacity: 0.4
	};	
	oClick.activate();	
	rClick.deactivate();
	removefeature();
	removeimages();
	redostack=[];
	fid = id;
	pointList = [];
	polygonFeature = null;
	map.events.unregister("click", map, myfunc2);
	map.events.register("click", map, myfunc2);
	map.events.unregister("click", map, myfunc1);
	map.events.unregister("click", map, myfunc)
}
function line_add(id, cv) {
	style_green = {
		strokeColor: "#" + cv
	};	
	oClick.activate();
	rClick.deactivate();
	removefeature();
	removeimages();
	redostack=[];
	fid = id;
	lineFeature = null;
	pointList = [];
	map.events.unregister("click", map, myfunc1);
	map.events.register("click", map, myfunc1);
	map.events.unregister("click", map, myfunc2);
	map.events.unregister("click", map, myfunc)
}
function myfunc1(evt) {
	if(pointList.length==1)
	{
	redostack=[];
	}
	lonlat = map.getLonLatFromViewPortPx(evt.xy);
	var point = new OpenLayers.Geometry.Point(lonlat.lon, lonlat.lat);
	pointList.push(point);
	lineFeature && vectorLayer.removeFeatures([lineFeature]);
	lineFeature = new OpenLayers.Feature.Vector(new OpenLayers.Geometry.LineString(pointList), null, style_green);
	lineFeature.id = fid;
	vectorLayer.addFeatures([lineFeature]);	
	if(pointList.length==2)
	 stackstatus();
}
function myfunc2(evt) {
	if(pointList.length==1)
	{
	redostack=[];
	}
	lonlat = map.getLonLatFromViewPortPx(evt.xy);
	var point = new OpenLayers.Geometry.Point(lonlat.lon, lonlat.lat);
	pointList.push(point);
	pointList.push(pointList[0]);
	point = new OpenLayers.Geometry.LinearRing(pointList);
	polygonFeature && vectorLayer.removeFeatures([polygonFeature]);
	polygonFeature = new OpenLayers.Feature.Vector(new OpenLayers.Geometry.Polygon([point]), null, style_green);
	polygonFeature.id = fid;
	vectorLayer.addFeatures([polygonFeature]);
	pointList.pop(pointList[0]);	
	if(pointList.length==2)
	   stackstatus();
}
function myfunc(evt) {
	lonlat = map.getLonLatFromViewPortPx(evt.xy);
	a = new OpenLayers.Geometry.Point(lonlat.lon, lonlat.lat);
	pointList.push(a);
	a = new OpenLayers.Feature.Vector(a, {
		id: fid
	},
	{
		externalGraphic: "../img/marker.png",
		graphicHeight: 17,
		graphicWidth: 16
	});
	a.id = fid;
	vectorLayer.addFeatures([a]);
	map.events.unregister("click", map, myfunc);
	document.getElementById('map').style.cursor='default';
	var x=document.getElementById('startPageFrame');
	x=(x.contentWindow||x.contentDocument);
	if(x.document)	
	{		x. document.getElementById('shape'+fid).style.display="";
	        x. document.getElementById('delete'+fid).style.display="";
			x.document.getElementById(parent.drawid).border=0;
	}	
	
}
function shape(id) {
	try {
		feature_vertices = (new OpenLayers.Format.WKT).write(vectorLayer.getFeatureById(id.toString())),
		load_video("#shape", "https://bhuvan-gp1.nrsc.gov.in/shape/script_exe/shp.php?id=" + langid, "Create shape file", "440", "195")
	} catch(b) {
		alert(b)
	}
};
function undo(type)
{		
		if(pointList.length>1)
		{
			var point=pointList.pop();
			redostack.push(point);   
			if(type=='line')
			{      
				lineFeature && vectorLayer.removeFeatures([lineFeature]);
				lineFeature = new OpenLayers.Feature.Vector(new OpenLayers.Geometry.LineString(pointList), null, style_green);
				lineFeature.id = fid;	
				vectorLayer.addFeatures([lineFeature]);
			}
			else
			{			
			    pointList.push(pointList[0]);			
				point = new OpenLayers.Geometry.LinearRing(pointList);
				polygonFeature && vectorLayer.removeFeatures([polygonFeature]);			
				polygonFeature = new OpenLayers.Feature.Vector(new OpenLayers.Geometry.Polygon([point]), null, style_green);
				polygonFeature.id = fid;
				vectorLayer.addFeatures([polygonFeature]);
				pointList.pop(pointList[0]);	
			}			
			stackstatus();			
}	
}
function stackstatus()
{
if(redostack.length==1)
{         
			  var x=document.getElementById('startPageFrame');
				x=(x.contentWindow||x.contentDocument);
				if(x.document)
				{
					var im=x.document.getElementById('redo'+fid);						
					im.src='img/redo_new.gif';			
				}
				else {alert('problem');}
}
if(redostack.length==0)
{
			  var x=document.getElementById('startPageFrame');
				x=(x.contentWindow||x.contentDocument);
				if(x.document)
				{  

					var im=x.document.getElementById('redo'+fid);
						im.src='img/redo_new_grey.gif';
						
				}
				else {alert('problem');}

}
if(pointList.length==2)
{
  
              var x=document.getElementById('startPageFrame');
				x=(x.contentWindow||x.contentDocument);
				if(x.document)
				{  
			
					
					var im=x.document.getElementById('undo'+fid);
					im.src='img/undo_new.gif';			
				}
				else {alert('problem');}			        

		
  }
  if(pointList.length==1)
  {
			  var x=document.getElementById('startPageFrame');
				x=(x.contentWindow||x.contentDocument);
				if(x.document)
				{  
			
					
					var im=x.document.getElementById('undo'+fid);
						
					im.src='img/undo_new_grey.gif';			
				}
				else {alert('problem');}
 }

}
function redo(type)
{
   
    if(redostack.length){
	var point=redostack.pop();		
	pointList.push(point);

  if(type=='line')
  {
	lineFeature && vectorLayer.removeFeatures([lineFeature]);
	lineFeature = new OpenLayers.Feature.Vector(new OpenLayers.Geometry.LineString(pointList), null, style_green);
	lineFeature.id = fid;	vectorLayer.addFeatures([lineFeature]);
  }
  else
  {
    
    pointList.push(pointList[0]);
	point = new OpenLayers.Geometry.LinearRing(pointList);
    polygonFeature && vectorLayer.removeFeatures([polygonFeature]);
	polygonFeature = new OpenLayers.Feature.Vector(new OpenLayers.Geometry.Polygon([point]), null, style_green);
	polygonFeature.id = fid;
	vectorLayer.addFeatures([polygonFeature]);
	pointList.pop(pointList[0])
  }
  stackstatus();
 
  }
  

}

function features_modify(type)
{
	document.getElementById('map').style.cursor='crosshair';
   removefeature();
   removeimages();
    for (var key in measureControls) {
        var control = measureControls[key];
		 control.deactivate();
       }
       
  
	   var x=document.getElementById('startPageFrame');
	   x=(x.contentWindow||x.contentDocument);
	   if(x.document)
	   {  
			x.document.getElementById(drawid).border='0';
	   }   
    
	drawid=type;	
    popupControl.deactivate();
	//wmsinfo.deactivate();
	modify.deactivate();	
	map.events.unregister("click", map, myfunc1);
	map.events.unregister("click", map, myfunc2);
	map.events.unregister("click", map, myfunc);	
    modify.activate();	
	oClick.activate();
	rClick.deactivate();

}

function removeimages()
{
var x=document.getElementById('startPageFrame');
			    x=(x.contentWindow||x.contentDocument);
			if(x.document)
			{  
				
			var im=x.document.getElementById('undo'+fid);
			if(im){
			im.parentNode.removeChild(im);
			im=x.document.getElementById('redo'+fid);
			im.parentNode.removeChild(im);
			}
			
			im=x.document.getElementById('delete'+fid);
			if(im){
             im.style.display="";
             x.document.getElementById('shape'+fid).style.display="";
             }			 
			}
			else {alert('problem');}

}
function removefeature()
{
   
   if(pointList.length==0)
	{
			var x=document.getElementById('startPageFrame');
			    x=(x.contentWindow||x.contentDocument);
			if(x.document){
	
				var im=x.document.getElementById('d'+fid);
			    if(im)
				im.parentNode.removeChild(im);	
				//alert('You have not created feature');	
				}			
	}

}

function onFeatureSelect1(evt) {
		var feature=evt.feature;
		var x=document.getElementById('startPageFrame');
		x=(x.contentWindow||x.contentDocument);
		if(x.document)
		{		
			x.document.getElementById('d'+feature.id).style.border='1px solid black';			
		}
		else
            alert('problem loading document');		
		
            //selectedFeature = feature;
			var info=feature.geometry.getArea();	

			if(info)
			{
			 info=getunits(info,'m','Area');
			 info=info/1000000; 
             popup = new OpenLayers.Popup.FramedCloud("chicken", 
                                     feature.geometry.getBounds().getCenterLonLat(),
                                     null,
                                     "<div style='font-size:.8em'>Feature " + feature.id + "<br> Area : " + info.toFixed(3) + "km<sup>2</" + "sup></div>",
                                     null, true);			

			}
			else{
					info=feature.geometry.getLength();					
					info=getunits(info,'m','Length');
					info=info/1000; 
					var popup = new OpenLayers.Popup.FramedCloud("chicken", 
                                     feature.geometry.getBounds().getCenterLonLat(),
                                     null,
                           "<div style='font-size:.8em'>Feature " + feature.id +"<br> Length : " + info.toFixed(3) + "km</div>",null, true);
				
			} 
            feature.popup = popup;
            map.addPopup(popup);
}		
function getunits(value,units,display)
{		
		var geomUnits=map.getUnits();
		var inPerDisplayUnit = OpenLayers.INCHES_PER_UNIT[units];
        if(inPerDisplayUnit) {
            var inPerMapUnit = OpenLayers.INCHES_PER_UNIT[geomUnits];
			if(display=='Area')
            value *= Math.pow((inPerMapUnit / inPerDisplayUnit), 2);
			else
			value *= (inPerMapUnit / inPerDisplayUnit);
        }
        return value;	
}		
function onFeatureUnselect1(evt){
var feature=evt.feature;
if(feature){		
		var x=document.getElementById('startPageFrame');
		x=(x.contentWindow||x.contentDocument);
		if(x.document)		{  
			x.document.getElementById('d'+feature.id).style.border='0';			
		}
		else
            alert('problem loading document');      
		map.removePopup(feature.popup);
         feature.popup.destroy();
         feature.popup = null;}
 }	
 
//need to check using in newdraw.php may be merge with load_video
//End of DRAW
function pop(name,w,left,top) {

var  pop1 = $(name).dialog({
        autoOpen: false,
        resizable: false,
        width: w,		
		position: [left,top],
		show:'slide',
		zIndex: 3000
    }); 
   pop1.dialog("open"); 
}
function removepop(name) {
if($(name).hasClass("ui-dialog-content"))
	$(name).dialog("close");	
}
//Add Layer
var layersbbox= new Array(),userlayers= new Array(), layerid=-1,userlyrinfo;
function add()
{
	document.getElementById('clrpicker').style.display='none';	
	document.getElementById('layers').innerHTML="<a id='KMLLayer' href='#' onclick='userkmllayer()'><b>KML</b></a><br><a id='Shapefile' href='#' onclick='shapefile()'><b>Shapefile</b></a> <br><a id='WMSLayer' href='#' onclick='userwmslayer()'><b>WMSLayer</b></a>";  
	var userdbox = $("#addlayers").dialog({
				autoOpen: false,
				resizable: false,
				width: 350,
				close: function () {}				
		});
	userdbox.dialog("open");
 }
 function userwmslayer()
 {	
document.getElementById("layers").innerHTML='<b>WMS URL</b>&nbsp&nbsp&nbsp&nbsp&nbsp<input id="wmsurl" type="Text"><br><i>eg: https://bhuvan-ras2.nrsc.gov.in/cgi-bin/LULC250K.exe</i><br><b>Layername</b>&nbsp&nbsp<input id="wmslayer" type="Text"><br><i>eg:LULC250K_1112</i><br><a style="cursor:pointer" onclick="back()"><img src="./html/images/MoveIcon.gif" >back</a><input type="button" value="Load" onclick="load_extwms()" style="float:right;color:blue;">';
 }
 function back()
 {
    
	document.getElementById('clrpicker').style.display='none';
	document.getElementById('layers').innerHTML=" <a id='KMLLayer' href='#' onclick='userkmllayer()'><b>KML</b></a><br><a id='Shapefile' href='#' onclick='shapefile()'><b>Shapefile</b></a> <br><a id='WMSLayer' href='#' onclick='userwmslayer()'><b>WMSLayer</b></a><br>";  
 }
 
 var elm;
function isValidURL(u){
  if(!elm){
    elm = document.createElement('input');
    elm.setAttribute('type', 'url');
  }
  elm.value = u;
  return elm.validity.valid;
}

 function load_extwms()
 {
      var url  = document.getElementById("wmsurl").value;
	  var name = document.getElementById("wmslayer").value;	
	  var layer_regex = /^[a-zA-Z0-9_-]+$/;

	  if(url==""||name=="")
	  {
	    alert('Please enter the url and layer name');
	  }
	  else if(!isValidURL(url))
	  {
		   alert('Please enter the valid url ');
	  }
	  else if (!layer_regex.test(name))
	  {
		   alert('Please enter valid layer name');
	  }
	  
	  else{ 
	 
				layerid=layerid+1;				
				userlayers[layerid] = new OpenLayers.Layer.WMS(
				"user:"+layerid, url,{layers:name,transparent: true},{opacity:0.5,format:"image/jpeg",attribution:name});		
				map.addLayer(userlayers[layerid]);	
				var frame = document.createElement("div");	
				frame.id="opacity_"+layerid;
				var inputElem = document.createElement("input");
				inputElem.id ='wms'+layerid;				
				inputElem.type = "checkbox" ;				
				inputElem.onclick = new Function('usrlyrsvisibility('+layerid+',\"wms\")');					    
				var labelSpan = document.createElement("span");
				labelSpan.innerHTML = name;
				labelSpan.onclick = new Function('usrlyrsvisibility('+layerid+',\"wms\")');
				labelSpan.style.verticalAlign =  "baseline"; 
				var labelSpan1 = document.createElement("span");	
	var s="<br><img title=\"delete layer\" alt=\"Remove layer\" src=\"./html/images/deleteIcon.gif\" onclick='document.getElementById(\"opacity_"+layerid+"\").style.display=\"none\",removelayer(\"user:"+layerid+"\")' style=\"cursor:pointer\" />";
    s = s+"&nbsp;&nbsp<img alt=\"-\" title=\"decrease opacity\" src=\"./html/images/minus.bmp\" / onclick=\"changeOpacity(-0.1,'user:"+layerid+"')\"> <input id=\"opacity_user:"+layerid+"\" type=\"text\" value=\"0.5\" size=\"1\" disabled=\"true\" />	<img alt=\"-\" src=\"./html/images/plus.bmp\" title=\"increase opacity\"  onclick=\"changeOpacity(0.1,'user:"+layerid+"')\"/>";	
				labelSpan1.innerHTML=s;				
				labelSpan1.style.verticalAlign =  "baseline"; 
				var br = document.createElement("br"); 				
				var mydiv=document.getElementById('mylayers');
				frame.appendChild(inputElem);
				inputElem.checked =true;
				frame.appendChild(labelSpan);				
				frame.appendChild(labelSpan1);	
				frame.appendChild(br);
				mydiv.appendChild(frame); 
				services('t',false);
           		$(".content").slideDown();
				$("#expand").attr("src", "img/sliderDec.png");					
				$("#addlayers").dialog("close");
		}	  
	
 }

 function changeOpacity(d, a) {
    var c = map.layers;
    for (var b = 1; b < c.length; b++) {
        var f = "opacity_" + a;
        if ( c[b].name == a) {
            var e = (parseFloat(OpenLayers.Util.getElement(f).value) + d).toFixed(1);
            e = Math.min(0.9, Math.max(0.1, e));
            document.getElementById(f).value = e;
            c[b].setOpacity(e)
        }
    }
} 

function shapefile()
{

document.getElementById("clrpicker").style.display='inline';
document.getElementById("layers").innerHTML=
"<form action='appapptools/userlayers/upload.php' method='post' enctype='multipart/form-data' target='upload_target' onsubmit='startUpload(\"zip\")' ><b>Load Zip file(.shp,.prj,.dbf .shx)</b><p id='zip_upload_process'>Loading...<br/><img src='loader.gif' /><br/></p><p id='zip_upload_form'><label><b> Shape File:</b><input name='upload'id='upload' type='file'  onchange='checkfilexttension(this,\"zip\")' /><br> </label> <label><a style='cursor:pointer;'onclick='back()'><img src='./html/images/MoveIcon.gif' >back</a><input type='submit' name='submitBtn'  id='zipfile' value='Upload' disabled='disabled' style='float:right;'/> </label><br><span id='ziperror'></span></p><br><iframe id='upload_target' name='upload_target' src='#' style='width:0;height:0;border:0px solid #fff;'></iframe></form>";
}


function stopUpload(success){
			var temp = new Array();
			temp = success.split(':');			
            success=temp[0];  			
			if(temp[0]=="Error"){			
				switch(temp[1]){
					case 'shp'	:   alert("Not able to find shp file.No SubFolders are allowed in Zipfile.");
									break;
					case 'prj'	:	alert("Not able to find prj file");
									break;
					case 'dbf'	:   alert("Not able to find dbf file");
								    break;
					case 'shx'	:	alert("Not able to find shx file");
								    break;
					case 'Unsuccess':alert("Error while uploading.Please try again");
								     break;
					case 'upload':   alert("Error while uploading.Zipfile should contain .shp,.shx,.prj,.dbf only");
								     break;
					case 'size'  :	alert("Upload zipfile of maximum 2MB.");
						             break;
					case 'default':alert("Zip files are only allowed for Upload");
				}
			
			}
			else{	
		  		layerid=layerid+1;	
				boundingbox(success,layerid);	
                var color=document.getElementById('clr').value;               				
				var layername="shapefile:"+success; //workspace:				
				userlayers[layerid] = new OpenLayers.Layer.WMS(
									  "user:"+layername, "https://bhuvan-gp1.nrsc.gov.in/bhuvan/shapefile/wms",{layers:layername,env:'color:0X'+color,transparent: true,styles:'usershapefile'},
									  {format:"image/jpeg",attribution:temp[1]});		
				map.addLayer(userlayers[layerid]);
				userlayersdisplay(layerid,'checkbox','shape',temp[1]);				
				services('t',false);
				$(".content").slideDown();				
				$("#expand").attr("src", "img/sliderDec.png");						
			}
			$("#addlayers").dialog("close");	
			document.getElementById('clrpicker').style.display='none';
				
}
function boundingbox(filename,id)
{
		if (window.XMLHttpRequest)		
			xmlhttp=new XMLHttpRequest();	
		else	
			xmlhttp=new ActiveXObject("Microsoft.XMLHTTP");	
		xmlhttp.onreadystatechange=function()
		{
				layersbbox[id]=null;		
				if (xmlhttp.readyState==4 && xmlhttp.status==200)
				{
					var txt=xmlhttp.responseText;	
					var lines = xmlhttp.responseText.split("<latLonBoundingBox>");    
					lines=lines[1].split("</latLonBoundingBox>");	   
					lines=lines[0].split("\n");
					var bounds=new Array();
					for(i=1;i<lines.length-2;i++){	        
						bounds[i-1]=lines[i].substring(10,lines[i].length-7);						
					}					
					var bounds1 = new OpenLayers.Bounds();
					bounds1.extend(new OpenLayers.LonLat(bounds[0],bounds[2]));
					bounds1.extend(new OpenLayers.LonLat(bounds[1],bounds[3]));						
					layersbbox[id]=bounds1;							
					map.zoomToExtent(bounds1);	
			    }
	   }

	   xmlhttp.open("GET","apptools/userlayers/read.php?filename="+filename,true);
	   xmlhttp.send();
}

	//common functions for shapefile and KML
	function usrlyrsvisibility(index,flag)
	{	
			//alert("Index..."+index);
			var vis=document.getElementById(flag+index).checked;			
			switch(flag)
			{
					case 'shape':
									userlayers[index].setVisibility(vis);
									if(vis){
										var bbox=layersbbox[index]
										if(bbox!=null)
										map.zoomToExtent(layersbbox[index]);
									}
									break;
				   case 'kml':
									kml_all[index].setVisibility(vis);
									break;
				   case 'wms':
									userlayers[index].setVisibility(vis);
									 break;
			 }	
}

function checkfilexttension(fname,type) { 
 
		   var fname = fname.value;
		   fname=fname.toLowerCase();
		   var index=fname.lastIndexOf(type);		
		  if(index!=-1) 
		  {	  
			document.getElementById(type+'file').disabled = false;	
			document.getElementById(type+'error').innerHTML='';			
		  }
		  else {		   
			fname.value = '';
			document.getElementById(type+'file').disabled = true;	
			alert('Error:Unsupported file format is loaded,load the'+type+'file');
			document.getElementById(type+'_upload_process').style.visibility = 'hidden';
			document.getElementById(type+'_upload_form').style.display = 'block';
			document.getElementById(type+'error').innerHTML='Error:Unsupported file format is loaded,load the'+type+'file';			
		  }
}
 

function startUpload(type){

document.getElementById(type+'_upload_process').style.visibility = 'visible';
document.getElementById(type+'_upload_form').style.display='none';
}
function userlayersdisplay(layerid,inputtype,layertype,name){

				var inputElem = document.createElement("input");
				inputElem.id =layertype+layerid;
				inputElem.name = 'vector';
				inputElem.type =inputtype ;				
				inputElem.value = name;				
				inputElem.onclick = new Function('usrlyrsvisibility('+layerid+',\"'+layertype+'\")');								
				var labelSpan = document.createElement("span");				
				labelSpan.innerHTML = name;
				labelSpan.onclick = new Function('usrlyrsvisibility('+layerid+',\"'+layertype+'\")');							
				labelSpan.style.verticalAlign =  "baseline"; 
				var br = document.createElement("br");  
				var mydiv=document.getElementById('mylayers');
                mydiv.style.display='block';				
				mydiv.appendChild(inputElem);
				inputElem.checked =true;		
				mydiv.appendChild(labelSpan);
				mydiv.appendChild(br);	

}
//end 
//Specific to Add KML
function userkmllayer()
{ 
 document.getElementById("layers").innerHTML=
"<form action='apptools/userlayers/uploadkml.php' method='post' enctype='multipart/form-data' target='upload_target_kml' onsubmit='startUpload(\"kml\")' >	<b>Load KML File</b><p id='kml_upload_process'>Loading...<br/><img src='loader.gif' /><br/></p><p id='kml_upload_form'><label><b> KML File:</b><input name='file' id='upload' type='file'  onchange='checkfilexttension(this,\"kml\")' /><br> </label> <label><a style='cursor:pointer;'onclick='back()'><img src='./html/images/MoveIcon.gif' >back</a><input type='submit' name='submitBtn'  id='kmlfile' value='Upload' disabled='disabled' style='float:right;'/> </label><br><span id='kmlerror'></span></p><br><iframe id='upload_target_kml' name='upload_target_kml' src='#' style='width:0;height:0;border:0px solid #fff;'></iframe></form>";
}
function stopUploadkml(response)
{
	response = response.split('::');
	if(response[0]=='Error')	
		 alert(response[1]);			   
	else	
	  loaduserkml(response[1],'/userkmlfiles/'+response[1]);
	$("#addlayers").dialog("close");		
}

function loaduserkml(name,layerurl){				
															
				var kmllayer = new OpenLayers.Layer.Vector(name, {
											'displayInLayerSwitcher':false,
											projection: map.displayProjection,
											strategies: [new OpenLayers.Strategy.Fixed()],
											protocol: new OpenLayers.Protocol.HTTP({
												url: layerurl,
												format: new OpenLayers.Format.KML({
													extractStyles: true,
													extractAttributes: true
												})
											})
										});	
									
				map.addLayer(kmllayer);	
				kml_all.push(kmllayer);
				popupControl.deactivate();		
				addselectcontrol();
				kmllayer.events.on({
				'featureselected': onFeatureSelect,
				'featureunselected': onFeatureUnselect            
				});					
				kmlid=kmlid+1;				
				name=name.split('_');				
				userlayersdisplay(kmlid,'checkbox','kml',name[1])		
				services('t',false);
				$(".content").slideDown();
				$("#expand").attr("src", "img/sliderDec.png");		
				
}
function addselectcontrol(){	
	 map.removeControl(popupControl);
	  popupControl=null;
	  var layers=map.getLayersByClass('OpenLayers.Layer.Vector');	  
	  popupControl = new OpenLayers.Control.SelectFeature(
          layers, {
                toggle: true
                //multiple: true
            }
        );
	map.addControl(popupControl);
	layers=null;
	popupControl.activate();
}
 function onFeatureSelect(event) { 
            var feature = event.feature;			
            // Since KML is user-generated, do naive protection against
            // Javascript.			
            var content =feature.attributes.description;
            if (content.search("<script") != -1) {
                content = "Content contained Javascript! Escaped content below.<br>" + content.replace(/</g, "&lt;");
            }			
			var popup = new OpenLayers.Popup.FramedCloud("chicken", feature.geometry.getBounds().getCenterLonLat(), new OpenLayers.Size(60, 10), "<div style='font-size:.8em' ><center>"+content+ "</div>", null, true);		
            feature.popup = popup;			
            map.addPopup(popup);
 }
 function onFeatureUnselect(event) {
            var feature = event.feature;
            if(feature.popup) {
                map.removePopup(feature.popup);
                feature.popup.destroy();
                delete feature.popup;
            }
		
 } 
//End of KML	
//end of addlayer code
		
//WMS Manager
		var urlmain;
		var input;
		var userurl="";
		var list="";
		var listheader="";
		var listcontents="";				
		function getXMLHTTP()
		{ 
			var xmlhttp=false;	
			try {
				xmlhttp=new XMLHttpRequest();
			}
			catch(e){		
				try
				{			
					xmlhttp= new ActiveXObject("Microsoft.XMLHTTP");
				}
				catch(e)
				{
					try
					{
						xmlhttp = new ActiveXObject("Msxml2.XMLHTTP");
					}
					catch(e1)
					{
						xmlhttp=false;
					}
				}
			}
			return xmlhttp;
		}
	
		function wmsLog(url, inp)
		{		
			var strURL="./apptools/wms/wmsLog.php?url="+encodeURIComponent(url)+"&inp="+inp;
			var req = getXMLHTTP();
			if (req)
			{
				req.onreadystatechange = function()
				{
					if (req.readyState == 4)
					{
						if (req.status == 200) {						
							//document.getElementById('layersdiv').innerHTML=req.responseText;						
						} else {
							alert("Please try again Server might be busy...");
						}
					}				
				}			
				req.open("GET", strURL, true);
				req.send(null);
			}		
		}
		
		function addWMSRequest(url)
		{		
			var newurl = userurl.split('?');
			var strURL="./apptools/wms/addWMS.php?url="+encodeURIComponent(newurl[0])+"&ver=1.1.1";
			var req = getXMLHTTP();
			if (req)
			{
				req.onreadystatechange = function() {
						if (req.readyState == 4) {
						// only if "OK"
						if (req.status == 200) {						
							document.getElementById("savewms").style.display = 'none';
							document.getElementById('msg').style.display='inline';
							document.getElementById('msg').innerHTML = '<span  style="color:#0000FF; font-family:Arial, Helvetica, sans-serif; font-size:9pt; font-weight:bold;">* Thankyou for your interest in sharing the WMS Services with community</span>';
						} else {
							alert("Please try again Server might be busy...");
						}
					}				
				}			
				req.open("GET", strURL, true);
				req.send(null);
			}		
		}
		
		function isUrl(s)
		{
			var regexp = new RegExp("^(http[s]?:\\/\\/(www\\.)?|ftp:\\/\\/(www\\.)?|www\\.){1}([0-9A-Za-z-\\.@:%_\+~#=]+)+((\\.[a-zA-Z]{2,3})+)(/(.)*)?(\\?(.)*)?");
			return regexp.test(s);
		}
		
		var resflag = 0;
		var urls = new Array();
		var uc = 0;
		var stVar;		
		function getLayers()
		{	
			document.getElementById('msg').style.display='none';
			document.getElementById("savewms").style.display = 'none';
			document.getElementById('msg').style.display='inline';
			document.getElementById('msg').innerHTML = '<span  style="color:#0000FF; font-family:Arial, Helvetica, sans-serif; font-size:9pt; font-weight:bold;">* Loading...Please wait</span>';
			document.getElementById("loadLayers").disabled = true;
			
			if(input != "list")
			{
				if(document.getElementById('urlinp').value == "")
				{
					document.getElementById("savewms").style.display = 'none';
					document.getElementById('msg').style.display='inline';
					document.getElementById('msg').innerHTML = '<span  style="color:#FF0000; font-family:Arial, Helvetica, sans-serif; font-size:9pt; font-weight:bold;">* Please Input Valid URL</span>';
					document.getElementById("loadLayers").disabled = false;
					return;
				}
				
				var wmsurl = document.getElementById('urlinp').value;
				var capurl = wmsurl.split('?');
				var newurl = capurl[0]+"?service=WMS&request=GetCapabilities";
				
				userurl = wmsurl;
				urlmain = wmsurl;
				
			}
			else 
			{
			
				if(document.getElementById('catalogue').value == "")
				{
					document.getElementById("savewms").style.display = 'none';
					document.getElementById('msg').style.display='inline';
					document.getElementById('msg').innerHTML = '<span  style="color:#FF0000; font-family:Arial, Helvetica, sans-serif; font-size:9pt; font-weight:bold;">* Please select WMS Provider from List</span>';
					document.getElementById("loadLayers").disabled = false;
					return;
				}
				var wmsurl = document.getElementById('catalogue').value;
				
				var newurl = wmsurl;
				urlmain = wmsurl
			}
			
			var strURL="select * from xml where url='"+newurl+"'";
			var lyrs;
		
			var wmslyrs = new OpenLayers.Layer.Vector("Vectors", {
							projection: new OpenLayers.Projection("EPSG:4326"),
							strategies: [new OpenLayers.Strategy.Fixed()],
							protocol: new OpenLayers.Protocol.Script({
								url: "http://query.yahooapis.com/v1/public/yql",
								params: {
									q: strURL
								},
								format: new OpenLayers.Format.XML(),
								parseFeatures: function(data) {
									clearTimeout(stVar);
									resflag = 1;
									lyrs = data.results;
									listLayers(lyrs);
								}
							})
						});	
							
						
			map.addLayers([wmslyrs]);	
			resflag = 0;
			stVar = setTimeout(enableLL, 60000);
		}
				
		
		function enableLL()
		{
			if(resflag == 0)
			{
				document.getElementById("loadLayers").disabled = false;
			
				document.getElementById("savewms").style.display = 'none';
				document.getElementById('msg').style.display='inline';
				document.getElementById('msg').innerHTML = '<span  style="color:#FF0000; font-family:Arial, Helvetica, sans-serif; font-size:9pt; font-weight:bold;">* No Layers are listed, Please Check URL once again</span>';
				return;
			}
		}
		
		function listLayers(response)
		{
			var mapurl = urlmain.split('?');
			var format = new OpenLayers.Format.XML();
			
			document.getElementById("loadLayers").disabled = false;
			
			if(response != "")
			{
				var resnew = "<?xml version='1.0' encoding='UTF-8'?>"+response;
				var resxml = format.read(resnew);
				
				if((resxml.getElementsByTagName('Service')) && (resxml.getElementsByTagName('Service').length > 0))
				{
					var stype = resxml.getElementsByTagName('Service');
					if((stype[0].getElementsByTagName('Name')[0].firstChild.nodeValue).match("WMS") == "WMS")
					{
						var CAPformat = new OpenLayers.Format.WMSCapabilities();
						var cap = CAPformat.read(resxml);
					   	if(cap.capability != null && cap.capability.layers.length > 0)
						{
							document.getElementById('msg').style.display='none';
							if(list == "")
							{
								listheader = "<div align='center' class='tableborder'>";
								listheader += "<table id='tabbed' border=1 cellspacing=0 cellpadding=0 width='80%' style='padding:5px' bgcolor='#FBFBEF'>";
								listheader += "<tr style ='font-family:arial; font-size:10pt; font-weight:bold; background-color:FAF8CC'><td style='text-align:center' height='12'>Overlay</td><td style='text-align:center' height='12'>Layername</td></tr>"; 
							}
							if(input == "user")
								document.getElementById("savewms").style.display = 'inline';
								document.getElementById('userurl').innerHTML = '<center><span  style="font-family:Arial, Helvetica, sans-serif; font-size:8pt;">WMS URL: '+userurl+'</span></center>';
						
							wmsLog(mapurl[0], input);
						}
						else
						{
							if(input == "user")
							{	
								document.getElementById("savewms").style.display = 'none';
								document.getElementById('msg').style.display='inline';
								document.getElementById('msg').innerHTML = '<span  style="color:#FF0000; font-family:Arial, Helvetica, sans-serif; font-size:9pt; font-weight:bold;">* No Layers are listed, Please Check URL and try again</span>';
								return;
							}			
							else if(input == "list")
							{	
								document.getElementById('msg').style.display='inline';
								document.getElementById('msg').innerHTML = '<span  style="color:#FF0000; font-family:Arial, Helvetica, sans-serif; font-size:9pt; font-weight:bold;">* No Layers are listed, Please try again</span>';
								return;
							}			
						}
					
						var newcontents = "";
						newcontents +="<tr style ='font-family:arial; font-size:8pt; background-color:FAF8CC'><td colspan='2' height='10' style ='text-align:center'> &nbsp "+mapurl[0]+"</td></tr>";
						
						urls[uc] = mapurl[0];
						uc ++;
						
						for (var i=0; i<cap.capability.layers.length; i++)
						{
							var layer_wms = cap.capability.layers[i];
							var chkid = "WMS_"+uc+"_"+layer_wms.name;
							var lyrname = layer_wms.name;
							newcontents +="<tr style ='font-family:arial; font-size:9pt; background-color:BBCCEE'><td height='10'  style ='text-align:center'><input type='checkbox' id='"+chkid+"' value='"+chkid+"' onclick='if(this.checked) {addWMSLayer(\""+lyrname+"\", \""+mapurl[0]+"\", \"image/png\", \"ESPG:4326\", \""+uc+"\");} else {removeWMSLayer(\""+lyrname+"\", \""+uc+"\");}'></td><td height='10' style ='text-align:left'> &nbsp "+lyrname+"</td></tr>";
						}
							
						if(listcontents == "")
						{
							listcontents = newcontents;
							list = listheader + listcontents;
						}
						else 
						{
							var temp = listcontents;
							listcontents = newcontents + temp;
							list = listheader + listcontents;
						}
						document.getElementById("layerlist").style.display = 'inline';
						document.getElementById("layerlist").innerHTML = list;
						
						checkAllLayers()
					
					}//ifOGC:WMS
					else
					{
						if(input == "user")
						{	
							document.getElementById("savewms").style.display = 'none';
							document.getElementById('msg').style.display='inline';
							document.getElementById('msg').innerHTML = '<span  style="color:#FF0000; font-family:Arial, Helvetica, sans-serif; font-size:9pt; font-weight:bold;">* Not a valid WMS URL, Please try again</span>';
							return;
						}			
						else if(input == "list")
						{	
							document.getElementById('msg').style.display='inline';
							document.getElementById('msg').innerHTML = '<span  style="color:#FF0000; font-family:Arial, Helvetica, sans-serif; font-size:9pt; font-weight:bold;">* Not a valid WMS URL, Please try again</span>';
							return;
						}			
					}
				}//ifservice
				else
				{
					if(input == "user")
					{	
						document.getElementById("savewms").style.display = 'none';
						document.getElementById('msg').style.display='inline';
						document.getElementById('msg').innerHTML = '<span  style="color:#FF0000; font-family:Arial, Helvetica, sans-serif; font-size:9pt; font-weight:bold;">* Not a valid WMS URL, Please try again</span>';
						return;
					}			
					else if(input == "list")
					{	
						document.getElementById('msg').style.display='inline';
						document.getElementById('msg').innerHTML = '<span  style="color:#FF0000; font-family:Arial, Helvetica, sans-serif; font-size:9pt; font-weight:bold;">* Not a valid WMS URL, Please try again</span>';
						return;
					}			
				}
			}//ifXML
			else
			{
				if(input == "user")
				{	
					document.getElementById("savewms").style.display = 'none';
					document.getElementById('msg').style.display='inline';
					document.getElementById('msg').innerHTML = '<span  style="color:#FF0000; font-family:Arial, Helvetica, sans-serif; font-size:9pt; font-weight:bold;">* No Layers are listed, Please Check URL and try again</span>';
					return;
				}			
				else if(input == "list")
				{	
					document.getElementById('msg').style.display='inline';
					document.getElementById('msg').innerHTML = '<span  style="color:#FF0000; font-family:Arial, Helvetica, sans-serif; font-size:9pt; font-weight:bold;">* No Layers are listed, Please try again</span>';
					return;
				}			
			}
		}
		
		function addWMSLayer(lyrname, lyrurl, format, proj, uc)
		{
			var newurl = lyrurl+"?service=WMS&version=1.1.1&request=GetMap";
			var wmslyr = new OpenLayers.Layer.WMS('WMS_'+uc+'_'+lyrname, newurl, {layers: lyrname, transparent:true, format: 'image/png'},{isBaseLayer:false});
			map.addLayer(wmslyr);
		}
		
		
		function checkAllLayers()
		{
			var l = map.layers;
			for (var i = l.length ; i > 0; i--)
			{
				if ((l[i-1].name).match("WMS_") == "WMS_")  
				{
					var chkid = l[i-1].name;
					if((document.getElementById(chkid)) && !(document.getElementById(chkid).disabled))
					{
						if(!(document.getElementById(chkid).checked))
							document.getElementById(chkid).checked = true;
					}
				}
			}
		}
		
		function removeWMSLayer(lyrname, uc)
		{
			lyrname = 'WMS_'+uc+'_'+lyrname;
			var l = map.layers;
			for (var i = 0; i < l.length; i++)
			{
				if (l[i].name == lyrname)  
				{
					map.removeLayer(l[i]);
					return
				}
			}
		}
		
		function removeAllLayers()
		{
			var l = map.layers;
			for (var i = l.length ; i > 0; i--)
			{
				if ((l[i-1].name).match("WMS_") == "WMS_")  
				{
					var chkid = l[i-1].name;
					map.removeLayer(l[i-1]);
					if((document.getElementById(chkid)) && !(document.getElementById(chkid).disabled))
					{
						if(document.getElementById(chkid).checked)
							document.getElementById(chkid).checked = false;
					}
				}
			}
		}
		
		function clearList()
		{
			list = "";
			listheader = "";
			listcontents = "";
			document.getElementById("layerlist").style.display = 'none';
			removeAllLayers();
		}
		
		function setWMS(inp)
		{
			document.getElementById('msg').style.display='none';
						
			if(inp == "UserURL")
			{
				input = "user"
				document.getElementById('catalogue').disabled = true;
				document.getElementById('urlinp').disabled = false;
			}
			if(inp == "Catalogue")
			{
				input = "list"
				document.getElementById('urlinp').disabled = true;
				document.getElementById('catalogue').disabled = false;
				document.getElementById("savewms").style.display = 'none';
			}
		}
		
		function loadwmsmgr(name, video, tit, w, h)
		{
			wmsmgrdbox = $(name).dialog({
				autoOpen: false,
				resizable: false,
				width: w,
				position: [350,100],
				close: function () { resetTimeout(); },
				zIndex: 3100,
				title: tit
			});
			wmsmgrdbox.load(video.replace(/ /g,"%20")).dialog("open");
		}
		
		function resetTimeout()
		{
			clearTimeout(stVar);
		}
		
		function setLayersList()
		{
			if(listcontents != "")
			{
				document.getElementById("layerlist").style.display = 'inline';
				document.getElementById("layerlist").innerHTML = list;
				checkAllLayers();
			}
		}
		
	//End...WMS Manager
		


	//Display of VGI
	function changeurl()
	{ 
		var category="";
		var checkboxes = new Array();    
		checkboxes = document['myform'].getElementsByTagName('input');
		for (var i=0; i<checkboxes.length; i++) {
				if (checkboxes[i].type == 'checkbox' && checkboxes[i].checked){
					 if(checkboxes[i].value!=100 &&checkboxes[i].value!=101 )               
						category=category+""+ checkboxes[i].value+",";
				}         
			}
		if(category=='')
		{  
		    var sql='12 12,12 12,12 12,12 12,12 12';	
			b11=res = encodeURI("/2dresources/user_content/portalviewernew.php?sql="+sql+"&category="+category+"&zoom="+0+"&username="+bhuvanusername);
			kml_all[2].refresh({url:b11});
			kml_all[2].setVisibility(false);		
		}
		else
		{
		    kml_all[2].setVisibility(true);
			category=category.slice(0,-1);
			var b11 = map.getExtent().toArray();		
			var	sql =""+b11[0]+" "+b11[1]+","+b11[0]+" "+b11[3]+","+b11[2]+" "+b11[3]+","+b11[2]+" "+b11[1]+","+b11[0]+" "+b11[1]+"";			
			b11=encodeURI("/2dresources/user_content/portalviewernew.php?sql="+sql+"&category="+category+"&zoom="+map.getZoom()+"&username="+bhuvanusername);
			kml_all[2].refresh({url:b11});
		}
	}
 
	
function onFeatureSelectR(event) {
var feature=event.feature
		selectedFeature = feature;		
		var attributes = feature.attributes;
		var popstr="<div style='font-size:10pt'><table border='0'>";
		popstr +="<tr><td colspan='2'><b>Message</b></td></tr>";										
		if(attributes.name)
			popstr +="<tr><td>"+attributes.name+"</td></tr>";
		
		if(attributes.username)
                             popstr += "<tr><td> <font color='red' >This information is posted by "+attributes.username+"</font></td></tr>";
		 if(attributes.photo)
                      popstr += "<tr><td><img src='https://bhuvan-app1.nrsc.gov.in/2dresources/user_content/upload/photos/"+attributes.photo+"' height='120' width='250'></img></td></tr>";	
		 if(attributes.posttime)
                              popstr += "<tr><td>Date of Creation: "+attributes.posttime+"</td></tr>";
                 popstr+="<tr><td>&nbsp;</td></tr>";
		 if(attributes.info)
                             popstr += "<tr><td width='250' valign='top'><i>Information : "+attributes.info+"</i></td></tr>";
						
		popstr +="</table></div>";
		popstr +="</table></div>";		
	var	popup = new OpenLayers.Popup.FramedCloud("chicken", feature.geometry.getBounds().getCenterLonLat(), null, popstr, null, true);
		feature.popup = popup;                
		map.addPopup(popup);
	}    
 function checkSelected(id)
{
	
	changeurl()
}
function selectAll(checktoggle,flag)
{
 
  	var checkboxes = new Array();         
  	 checkboxes = document['myform'].getElementsByTagName('input');
   	 for (var i=0; i<checkboxes.length; i++)  {
		if (checkboxes[i].type == 'checkbox') {
      	 checkboxes[i].checked = checktoggle;        
		}        
	}	
	changeurl();
	
}


function ajax2(url,div_name)
{	
	var req = getXMLHTTP();		
		if (req) {			
			req.onreadystatechange = function() {
				if (req.readyState == 4){					
					if (req.status == 200) 	{					
					document.getElementById(div_name).innerHTML=req.responseText;
					if(bhuvanusername=='empty'){
					var k= document.getElementById('minuslevel102');				
						if(k)
					k.style.display='none';
					}
				var sql='12 12,12 12,12 12,12 12,12 12';	
				b11=encodeURI("/2dresources/user_content/portalviewernew.php?sql="+sql+"&category="+''+"&zoom="+0+"&username="+bhuvanusername);
				kml_all[2].setVisibility(true);
				kml_all[2].refresh({url:b11});					
					}
				}				
			}			
			req.open("GET", url, true);
			req.send(null);
		}			
}
function poidivload(){			
		//ajax2("get/poidivnew.php","poidiv");
}
var popup;
var clusterflag='act';
function moveChanged () {
		var no=map.getZoom();
		var flag=kml_all[0].getVisibility();
		if(no==12&&flag&&clusterflag=='act')
		 {
			kml_all[0].strategies[1].deactivate();
			kml_all[0].refresh({force: true});
			clusterflag='deact';
			
		 }
		 else if(flag&&clusterflag=='deact')
		 {
		 
					kml_all[0].strategies[1].activate();
					kml_all[0].refresh({force: true});
					clusterflag='act';
		 }
			
		if(no<7)
		{
			/*if(wmsinfo)
				wmsinfo.deactivate();*/
			
		}
		else{
			//wmsinfo.activate();	
			
        }			
		if(kml_all[2].getVisibility())
			changeurl();
		
} 
//end of Add Content and display of vgi
//Newly Added Code 12-08-13
function hideshowmap()
{
$("#LeftAreaTD").toggle(1000);
 setTimeout(function(){map.updateSize();},1500);
if(document.getElementById('hideshowimg').getAttribute('src')=='img/minimize.png')
	$("#hideshowimg").attr("src", "img/maximize.png");
else{
	  if(document.getElementById('poidiv').innerHTML=='')
			poidivload();	
	  $("#hideshowimg").attr("src", "img/minimize.png");
	}	
} 
  var navflag=0;
function showNav()
{
		if (navflag==0)
		{
			document.getElementById('accordion').style.visibility="visible";
			document.getElementById('more').innerHTML='Less';
			navflag=1;
		}
		else
		{
			document.getElementById('accordion').style.visibility="hidden";
				document.getElementById('more').innerHTML='More';
			navflag=0;
		}
}  
	function map_hybrid(base, sat, admin, trn)
	{
		var no=map.getNumZoomLevels();
		
		if(no==8&&trn==false)
			setpanzoombar(11);		
		
		IRSlayer.setVisibility(sat);
		basemap.setVisibility(base);
		admin_grouped.setVisibility(admin);		
		terrainlayer.setVisibility(trn);
		waterbodies_grouped.setVisibility(trn);		
		
		if(base == true)
			msflag = 'm';
		else if(sat == true && admin == true)
			msflag = 'h';
		else if(sat == true)
			msflag = 's';
		else if(trn == true)
			msflag = 't';
		
		checkGWLayer();
	}

	
	function services(path,flag)
	{	
		if($('#lgeom_info').attr("src").match("infono.png"))			
		{
			$('#lgeom_info').attr("src","img/info.png");
			lgeominfo.deactivate();
			if(lgeominfo)
				map.removeControl(lgeominfo);
		}
		
		if(document.getElementById('hideshowimg').getAttribute('src')=='img/maximize.png')
		{
				
				$("#LeftAreaTD").show(1000);
				$("#hideshowimg").attr("src", "img/minimize.png");
				setTimeout(function(){map.updateSize();},1500);
				if(document.getElementById('poidiv').innerHTML=='')
						poidivload();	
					
		}
		if(flag) 
			document.getElementById("startPageFrame").setAttribute('src',path+"?id="+langid); 
	 
	}
	
	function rediff() {
		if (document.getElementById('chkbx1').checked) {
				redifflayer.setVisibility(true);
				
			}
		else 
		{
			redifflayer.setVisibility(false);
			
		} 
	}
	
function transport(flag) {

transportnetwork.setVisibility(flag);
	 
}
function gphotos(flag) {
	if (flag) {
			kml_all[0].setVisibility(true);			
		}
	else 
	{
		
		kml_all[0].setVisibility(false);
		
	} 
}
function watershed(flag)
{
		watershed_grouped.setVisibility(flag);
}
function handleClick(b, a)
	{
		document.getElementById(b).style.display = "none";
		
		document.getElementById(a).style.display = "block";
		
	}
	
	function setpanzoombar(levels)
	{
		map.removeLayer(dummylayer);
			
		if(levels==8)
		{
			map.resolutions.splice(8, 3);
		}
		else
		{ 
			map.resolutions.splice(8, 0, 0.000021457672119140625, 0.000010728836059570312, 0.000005364418029785156);
		}
		map.numZoomLevels=levels;
		map.addLayer(dummylayer);
	}
	
function AddLayer(layername,displayname,url)
{
if(url==0)
	url = ["https://bhuvan-vec1.nrsc.gov.in/bhuvan/gwc/service/wms/"];
var labellayer=new OpenLayers.Layer.WMS(displayname, url, 
					  {layers: layername,transparent: true},{transitionEffect:null});
map.addLayer(labellayer);					  
}
//code for right click
 function rightpop(e) {
	
var lonlat = map.getLonLatFromViewPortPx(e.xy);
$("div.popup").remove();
$("<div class='popup' id='rightpop' ><table width='140px' style='cursor:pointer;'><tr style='background-color:#ffffff;' onmouseover='this.style.background=\"#f6e3ce\"' onmouseout='this.style.background=\"#ffffff\"'  width='130px' ><td> &nbsp;&nbsp;<a onclick='raddcontent("+lonlat.lat+","+lonlat.lon+")' >Add Content</a> &nbsp;&nbsp;  <a id='closepop'  ><img src='img/closetool.jpg' height='15px' width='15px' onclick='rclosepopup()'/></a></td></tr><tr style='background-color:#cef6ec' onmouseover='this.style.background=\"#f6e3ce\"' onmouseout='this.style.background=\"#cef6ec\"'><td> &nbsp;&nbsp;<a onclick='rsuggest("+lonlat.lat+","+lonlat.lon+")' >Suggestion</a></td></tr></td> </div>").appendTo("body");
document.getElementById("rightpop").style.left=e.clientX+'px';
document.getElementById("rightpop").style.top=e.clientY+'px';

}
       
function rsuggest(lat,lon)
{
if($("#addcontent").hasClass("ui-dialog-content"))
	$("#addcontent").dialog("close");
	
if(bhuvanusername == "empty")
load_video('#suggestFrame','get/load.php?x='+lat+'&y='+lon,'Suggestions','505','504');
else
load_video('#suggestFrame','get/load.php?x='+lat+'&y='+lon+'&u='+bhuvanusername,'Suggestions','505','504');
addmarker(lat,lon);
rclosepopup();
}

function raddcontent(lat,lon)
{
var lat = lat;
var lon = lon;


var url = "https://bhuvan-app1.nrsc.gov.in/2dresources/user_content/addContentFrame.php?x="+lat+"&y="+lon;
rclosepopup();
services('t',false);
if(bhuvanusername == "empty")
{
load_video('#LoginFrame','loading.php?q=login.php','Login','900','700');
$('#LoginFrame').bind('dialogclose',function(event){
$('#LoginFrame').unbind();
if(bhuvanusername == "empty")
return;
loadaddcontent("#addcontent", url, "Add Content", "390", "520");
click.activate();
addmarker(lat,lon);

});
return;
}
loadaddcontent("#addcontent", url, "Add Content", "390", "520");
click.activate();
addmarker(lat,lon);

}

function rclosepopup()
{
document.getElementById("rightpop").style.display="none";
}
var markerlayer=null;
function addmarker(x,y) {
if(markerlayer){
markerlayer.removeAllFeatures();
}
else{
markerlayer = new OpenLayers.Layer.Vector("Simple Geometry", {	style: layer_style,	renderers: renderer});
map.addLayer(markerlayer);	
}
var a = new OpenLayers.Geometry.Point(y,x);
a = new OpenLayers.Feature.Vector(a, {
		id: fid	},	{ externalGraphic: "img/marker.png", graphicHeight: 17, graphicWidth: 16	});
markerlayer.addFeatures([a]);

map.setLayerIndex(markerlayer, 999);
}
//right click ends here


var msflag = "m";
function setbaselayer(param)
{ 
	 switch(param)
	 {
	
	   case 'm':map_hybrid(true,false,true,false);	  
				document.getElementById('radio1').checked=true;					 
				msflag = 'm';
	            break;
	   case 's':map_hybrid(false,true,false,false);
				document.getElementById('radio2').checked=true;
				msflag = 's';
	            break;
	   case 'h':map_hybrid(false,true,true,false);
				document.getElementById('radio3').checked=true;
				msflag = 'h';
	            break;
	   case 't':map_hybrid(false,false,false,true);
				setpanzoombar(8);	
				document.getElementById('radio4').checked=true;
				msflag = 't';
	            break;
	 
	 }	 
		$( "#radio" ).buttonset();	
		
}
	
//end
function statusselect(event) { 
            var feature = event.feature;			
            var content =feature.attributes.description;
            var t=content.split("_");		
			zoom_in(t[1],t[0],5);
 }
 
	
	
	
	
	var lgeominfo, popups = {}, popup;
	
	
	function getLGEOMFeatures()
	{
		var layer="";
		var l = map.layers;
				
		for (var i = l.length ; i > 0; i--) 
			if(l[i-1].name == "GW_LGEOM")
				layer = l[i-1];
		
		if(lgeominfo)
			map.removeControl(lgeominfo);
		
		lgeominfo = new OpenLayers.Control.WMSGetFeatureInfo({
			url: "https://bhuvan-vec1.nrsc.gov.in/bhuvan/wms",
			title: 'LGEOM Information',
			layerUrls:["https://bhuvan-vec1.nrsc.gov.in/bhuvan/gwc/service/wms"],     
			layers:[layer],
			queryVisible: true,
			maxFeatures:1,	
			eventListeners: {
				getfeatureinfo: function (event)
				{
					
					var lonlat = map.getLonLatFromViewPortPx(event.xy);
					var text;
					
					/*if(popup)
						popup.destroy();	
							
					popup = new OpenLayers.Popup.FramedCloud("chicken", map.getLonLatFromPixel(event.xy), null, "<div style='font-size:.8em' ><center>"+event.text+ "</div>", null, true, function (event) {
								delete popups[this.id];
									this.hide();
									OpenLayers.Event.stop(event);
					});
							
					map.addPopup(popup, true);*/
					
					if(markerlayer && markerlayer.features.length > 0)
						markerlayer.removeAllFeatures();
				
					if(vlayer && vlayer.features.length > 0)
						vlayer.removeAllFeatures();
						
					addInfo("<div style='font-size:.8em' ><center>"+event.text+"</div>");
					addmarker(lonlat.lat, lonlat.lon);
				}
			}
		});
		map.addControl(lgeominfo);
	}
	
	
	function legend()
	{
		var lyrList = ["GW_LGEOM", "GW_STRU1", "GW_STRU2", "GW_WRDPL", "GW_WRDPP", "GW_PANCHAYAT", "GW_LINEAMENT", "GW_WELLS"];
		var legNames = ["Ground Water Prospects", "Structures", "Hydrogeology Lines", "Recharge Struture Type-1", "Recharge Structure Type-2", "Panchayat", "Lineament", "Wells"];
		var imgStr = "";
		var src = "";
		var l = map.layers;
		var sid = document.getElementById("stateid").value;
		sid = sid.split("_");
		
		for (var i = l.length ; i > 0; i--) 
		{
			if(lyrList.indexOf(l[i-1].name) >= 0)
			{
				if(l[i-1].getVisibility())
				{
					if(l[i-1].name == "GW_LGEOM")
					{
						src = "https://bhuvan-vec1.nrsc.gov.in/bhuvan/wms?REQUEST=GetLegendGraphic&VERSION=1.0.0&FORMAT=image/png&LAYER="+"gw:GA_LGEOM"+"&LEGEND_OPTIONS=bgColor:0xFBFBEF";
					}
					else if(l[i-1].name == "GW_STRU1")
					{
						src = "https://bhuvan-vec1.nrsc.gov.in/bhuvan/wms?REQUEST=GetLegendGraphic&VERSION=1.0.0&FORMAT=image/png&LAYER="+"gw:GA_STRU1"+"&LEGEND_OPTIONS=bgColor:0xFBFBEF";
					}
					imgStr+="<b>"+legNames[lyrList.indexOf(l[i-1].name)]+"</b><br>";
					imgStr+="<img align='center' valign='center' src='"+src+"'/>";
					imgStr+="<br>";
				}
			}
		}	
		if(!imgStr){
				src='https://bhuvan-vec1.nrsc.gov.in/bhuvan/wms/?REQUEST=GetLegendGraphic&VERSION=1.0.0&FORMAT=image/png&LAYER=gw:GA_LGEOM&LEGEND_OPTIONS=bgColor:0xFBFBEF;forceLabels:on';
				imgStr+="<img align='center' valign='center' src='"+src+"'/>";
			}
			document.getElementById('legcontent').innerHTML=imgStr;
			popDialog("#legenddiv", "Legend", 350, 400);
	}
	
	function removeGridLayer()
	{
		lyrname = 'GridLayer';
		var l = map.layers;
		for (var i = l.length ; i > 0; i--)
		{
			if (l[i-1].name == lyrname)  
			{
				map.removeLayer(l[i-1]);
				return;
			}
		}
	}
	
	
	
	
	function popDialog(name, tit, w, h)
	{
		var  pop1 = $(name).dialog({
				autoOpen: false,
				resizable: false,
				width: w,
				height: h,				
				position: [300, 125],
				close: function () {  },
				show:'slide',
				zIndex: 3000,
				title: tit
			}); 
		   pop1.dialog("open"); 
	}

	function identifyInfo(val)
	{
		if(val == "lgeom")
		{
			if((document.getElementById("lgeom_cb").checked))
			{
				if($('#lgeom_info').attr("src").match("info.png"))
				{
					$('#lgeom_info').attr("src","img/infono.png");
					getLGEOMFeatures();
					
					lgeominfo.activate();
				}
				else if($('#lgeom_info').attr("src").match("infono.png"))			
				{
					$('#lgeom_info').attr("src","img/info.png");
					lgeominfo.deactivate();
					if(lgeominfo)
						map.removeControl(lgeominfo);
				}
				//if($('#wellinfo').attr("src","img/info.png")
			}		
			else
				alert("Please Overlay Ground Water Prospects Layer");
		}
		else if(val == "wells")
		{
			if((document.getElementById("wells_cb").checked))
			{
				if($('#wells_info').attr("src").match("info.png"))
				{
					$('#wells_info').attr("src","img/infono.png");
					getWellFeatures();
					wellinfo.activate();
				}
				else if($('#wells_info').attr("src").match("infono.png"))			
				{
					$('#wells_info').attr("src","img/info.png");
					wellinfo.deactivate();
					if(wellinfo)
						map.removeControl(wellinfo);
				}
				//if($('#wellinfo').attr("src","img/info.png")
			}		
			else
				alert("Please Overlay Wells");
		}
	}
	
	function disableInfo(val)
	{
		var id = "#"+val+"_info";
		if(val == "lgeom")
		{
			if($(id).attr("src").match("infono.png"))			
			{
				$(id).attr("src","img/info.png");
				//var ctr = val+"info";
				if(val == "lgeom")
					lgeominfo.deactivate();
			}
		}
		else if(val == "wells")
		{
			if($(id).attr("src").match("infono.png"))			
			{
				$(id).attr("src","img/info.png");
				//var ctr = val+"info";
				if(val == "wells")
					wellinfo.deactivate();
			}
		}
	}
	
	
	function statechange(val)
	{
		val =val.split("_");
		if(val[0]=="" || val[0]=="Select")
		{
			map.setCenter(new OpenLayers.LonLat(81.6, 22.5), 0);
			if (feature != null) {	
				vlayer.destroyFeatures(feature);			
			}
			removeAllGWLayer();
			
			resetGWLayers();
			
			document.getElementById("Val").value = "";
			//document.getElementById("Val").disabled = true;
			
			document.getElementById('gwlyrs').style.display='none';
			
			document.getElementById("swipe").style.display = 'inline';
			
			if(infodbox)
				infodbox.dialog("close");
			
			if(markerlayer && markerlayer.features.length > 0)
				markerlayer.removeAllFeatures();
				
			if(vectors1 && vectors1.features.length > 0)
				vectors1.removeAllFeatures();
			
			return;
		}
		else		
		{
			document.getElementById('gwlyrs').style.display='inline';
			
			if (feature != null) {	
				vlayer.destroyFeatures(feature);			
			}
			
			removeAllGWLayer();
			
			resetGWLayers();
			
			zoom_to_layer(val[2],val[1],val[4],val[3]);
			document.getElementById("Val").value = "";
			//document.getElementById("Val").disabled = false;
			
			$(".content").slideUp(1);	
			$("#gwi").slideDown();	
			
			//AN_6.758_92.208_13.676_93.948_ANDAMAN AND NICOBAR_35_1_1
			
			if(val[7] == 1)
				document.getElementById('lgeom_cb_div').style.display='inline';
			else
				document.getElementById('lgeom_cb_div').style.display='none';
			
			if(val[8] == 1)
				document.getElementById('stru1_cb_div').style.display='inline';
			else
				document.getElementById('stru1_cb_div').style.display='none';
			
			if(val[6] != "")
				getGWQLayers(val[6]);
			
			//if(val[6] != "")
				//getGW10KLayers(val[6]);
			
			document.getElementById('swipe').style.display='inline';
			
			getDistrictList(val[0], val[5]);
			//$("#addinfo").dialog("close");
			
			if(infodbox)
				infodbox.dialog("close");
			
			if(markerlayer && markerlayer.features.length > 0)
				markerlayer.removeAllFeatures();
				
			if(vectors1 && vectors1.features.length > 0)
				vectors1.removeAllFeatures();
		
		}
	}
	
	function zoom_to_layer(lon1,lat1,lon2,lat2)
	{
		var bounds = new OpenLayers.Bounds(lon1,lat1,lon2,lat2);
		map.zoomToExtent(bounds, true);
	}
	
		
	function addGWLayer(val)
	{
		var lyrurl = "https://bhuvan-vec1.nrsc.gov.in/bhuvan/gwc/service/wms";
		var lycode = "";
		var sid = document.getElementById("stateid").value;
		if(sid == "")
		{
			alert("Please Select State First");
			document.getElementById(val).checked = false;
			return;
		}
		sid = sid.split("_");
		
		
		
		val =val.split("_");
		if(val[0]=="")
			return;
		else
		{
			lyrcode = val[0];
			var lyrname = "GW_"+lyrcode.toUpperCase();
			var lyr = "gw:"+sid[0]+"_"+lyrcode.toUpperCase();
		}
				
		var gwlyr = new OpenLayers.Layer.WMS(lyrname, lyrurl, 
												{
													layers: lyr,
													transparent: true
												}, 
												{
													isBaseLayer: false,
													transitionEffect:null,
												});
		
		map.addLayer(gwlyr);
		
		
		var l = map.layers;
		
		for (var i = l.length ; i > 0; i--)
		{
			if (l[i-1].name == "GW_STRU1")  
			{
				map.setLayerIndex(l[i-1], 996);  
				return
			}
			else if(l[i-1].name == "GW_LGEOM")
			{
				if(msflag != 'h')
					admin_grouped.setVisibility(true);
				map.setLayerIndex(admin_grouped, 997);
			}
		}
		
		if(vlayer && vlayer.features.length > 0)
			map.setLayerIndex(vlayer, 999);  
			
		if(vectors1 && vectors1.features.length > 0)
			map.setLayerIndex(vectors1, 999);  	
			
		/*admin_grouped.setVisibility(true);
		map.setLayerIndex(admin_grouped, 997);*/
	}
	
	function removeGWLayer(val)
	{
		var lyrcode = "";
		val =val.split("_");
		if(val[0]=="")
			return;
		else
		{
			lyrcode = val[0];
			var lyrname = "GW_"+lyrcode.toUpperCase();
		}
		
		
		var l = map.layers;
		
		for (var i = l.length ; i > 0; i--)
		{
			if (l[i-1].name == lyrname)  
			{
				if(l[i-1].name == "GW_LGEOM")
				{
					if(msflag != 'h')
						admin_grouped.setVisibility(false);
					disableInfo(val[0]);
				}
				map.removeLayer(l[i-1]);
				return;
			}
		}
	}
	
	
	function removeAllGWLayer()
	{
		var lyrList = ["GW_LGEOM", "GW_STRU1", "GW_STRU2", "GW_WRDPL", "GW_WRDPP", "GW_PANCHAYAT", "GW_LINEAMENT", "GW_WELLS"];
		var l = map.layers;
		
		for (var i = l.length ; i > 0; i--) 
		{
			if(lyrList.indexOf(l[i-1].name) >= 0)
			{
				if(lyrList[lyrList.indexOf(l[i-1].name)] == "GW_LGEOM")
				{
					disableInfo('lgeom');
					//document.getElementById('lgeom_cb').checked = false;
				}	
				
				var cb = (lyrList[lyrList.indexOf(l[i-1].name)]).split("_");
				cb = (cb[1].toLowerCase())+"_cb";
				document.getElementById(cb).checked = false;
				map.removeLayer(l[i-1]);
			}
		}	
	}
	
	
	//State wise Search
	var searchdialog, sflag=0, flag1=0, vlayer=null, feature=null, fsearch=0;
	function sendsearch() {
		
		searchdialog = $("#search").dialog({
			autoOpen:false,
			resizable:false,
			width:425,
			height:240,
			overflow:'auto',		
			close: function () {},
			zIndex: 3000
		});
		searchdialog.dialog("open");
	}

	function showResult(str)
	{
		var x = document.getElementById("stateid");
		var s  = (x.options[x.selectedIndex].text).toUpperCase();
		
		var regexLetter = /[a-zA-Z]/;
		if (str.length<4)
		{
			return;
		}
		if(!regexLetter.test(str))
		   return;
		if (window.XMLHttpRequest)
		{
		  xmlhttp=new XMLHttpRequest();
		}
		else
		{
		  xmlhttp=new ActiveXObject("Microsoft.XMLHTTP");
		}
		xmlhttp.onreadystatechange=function()
		{
			  if (xmlhttp.readyState==4 && xmlhttp.status==200)
			  {  
					var m=xmlhttp.responseText;
					document.getElementById("livesearch").innerHTML=m;
					document.getElementById("live").innerHTML=m;
					
					if(fsearch==0&&m!=""){
					document.getElementById("live").style.border="1px solid #A5ACB2";
					document.getElementById("live").style.background="white";
					document.getElementById("live").style.display="block";	}
					if(sflag){
							sflag=0;
							
							document.getElementById('live').style.display='none';
							if(m=="")
							{
								
								alert("Results not found");
								
								return false;
							}
							if(document.getElementById("searchnum").innerHTML=="1")
							{
								var k=document.getElementById("0").innerHTML;
								var temp=new Array();
								temp=k.split(',');
								m=document.getElementById("Val").value;
								if(temp[0].toLowerCase()==m.toLowerCase())
								{
									k= document.getElementById("1").innerHTML;	                   
									temp=k.split(',');
									m=parseFloat(temp[0]);
									k=parseFloat(temp[1]);
									searchLatLon(m, k)
									//testing(m,k);
									return ;
								}
							}
							sendsearch(); 
			
					}
			  }
		}
		
		//xmlhttp.open("GET","apptools/search/indiagw.php?q="+str+"&s="+s,true);
		xmlhttp.open("GET","apptools/search/india.php?q="+str,true);
		
		/*if(s != "")
			xmlhttp.open("GET","apptools/search/indiagw.php?q="+str+"&s="+s,true);
		else
			xmlhttp.open("GET","apptools/search/india.php?q="+str,true);*/
			
		xmlhttp.send();
	}

	function test(a) {
		var b = document.getElementById(a).innerHTML;
		document.getElementById("Val").value = b;
		fsearch = 1;
		globle = parseFloat(a) + 1;
		globle = "" + globle;
		globle = document.getElementById(globle).innerHTML;
	}
	function test2() {
		document.getElementById("live").style.display = "none";
		searchdialog && searchdialog.dialog("close");
		Go();
	}
	function remove1(a) {
		document.getElementById(a).value = "";
		fsearch = 0;
	}
	function Go(){
		document.getElementById('live').style.border='0';
		document.getElementById('live').style.display='none';
		var m = document.getElementById('Val');
		var n=""+m.value;  
		if (n == "") {
			alert("Cannot be empty")
			return false;
		}
		if (measureflag == 1) measure.deactivate();
			measureflag = 0;
		var iChars = "!@#$%^&*()+=[]\\\';/{}|\":<>?";
		for (var i = 0; i <n.length; i++) {
			 if (iChars.indexOf(n.charAt(i)) != -1) {
				  alert("pls dont give special characters");
				return false
			 }
		}
		var regexLetter = /[a-zA-Z]/;
		if (regexLetter.test(n)) {       
			   if(fsearch==1)
			   {  
				  
					if(searchdialog)
						searchdialog.dialog("close");					
						
					n=globle;
					var temp = new Array();
					temp = n.split(',');
					var l = parseFloat(temp[0])
					var k = parseFloat(temp[1]); 
					searchLatLon(l, k)					
					//testing(l,k);		  
			   }  
			   else
			   {			
					sflag=1;
					showResult(m.value);		
			   }
		}
		else
		{
		
			var temp = new Array();
			temp = n.split(',');
			var l = parseFloat(temp[0])
			var k = parseFloat(temp[1]); 
				
			searchLatLon(l, k);
			//testing(l,k);	
		}
		
	}

	function testing(l, k) {
	 
		if(vlayer==null)
		{
			vlayer = new OpenLayers.Layer.Vector("drawings1", {displayInLayerSwitcher: false});
			map.addLayer(vlayer);	 
		}

		if ((k < -180 || k > 180 )|| (l < -90 || l > 90) ){
			alert("Please Enter Correct Range...");
		} else {
			if (feature != null) {	
				vlayer.destroyFeatures(feature);			
			}
			feature = new OpenLayers.Feature.Vector(new OpenLayers.Geometry.Point(k, l), {
				some: "data"
			}, {
				externalGraphic: "../img/marker.png",
				graphicHeight: 17,
				graphicWidth: 16
			});      
			vlayer.addFeatures(feature);	
			map.setLayerIndex(vlayer, 999);  			
			var h = map.getZoom();
			if (h > 3) {
				map.setCenter(new OpenLayers.LonLat(k, l), h);
			} else {
				map.setCenter(new OpenLayers.LonLat(k, l), 3);
			}
		}
	}
	$(document).keypress(function(e){
			if(e.which==13)
			{
				Go();
				return false;
			}
		});
		
		
	function searchLatLon(lat, lon)
	{
		var x = document.getElementById("stateid");
		var s  = (x.options[x.selectedIndex].text).toUpperCase();
		
		var xmlhttp;
		if (window.XMLHttpRequest)
			xmlhttp=new XMLHttpRequest();
		else
			xmlhttp=new ActiveXObject("Microsoft.XMLHTTP");
		
		xmlhttp.onreadystatechange=function()
		{
			if (xmlhttp.readyState==4 && xmlhttp.status==200)
			{  
				res=xmlhttp.responseText;
				if(res == "NO STATE")
				{
					alert("You have searched for the location falling outside India");
				}
				else if(res == "SAME STATE")
				{
					testing(lat,lon);
					
					if(document.getElementById("lgeom_cb").checked)
					{
						var coordinate = new OpenLayers.LonLat(lon, lat);
						var pixel = map.getPixelFromLonLat(coordinate);
							
						identifyLGEOMInfo('lgeom');
						lgeominfo.request(pixel);
					}
					else
					{
						addGWLayer("lgeom_cb");
						document.getElementById("lgeom_cb").checked = true;
						
						var coordinate = new OpenLayers.LonLat(lon, lat);
						var pixel = map.getPixelFromLonLat(coordinate);
						
						identifyLGEOMInfo('lgeom');
						lgeominfo.request(pixel);
					}
				}
				else
				{
					var statename = res;
					var sid = document.getElementById('stateid');
					var stateindex = 0;
					var stateflag = 0;
					for (var i = 0; i < sid.options.length; i++) {
						if (sid.options[i].text === statename) {
							stateindex = i;
							//sid.selectedIndex = i;
							stateflag = 1;
							break;
						}
					}
					
					if(document.getElementById('stateid').value != "")
					{
						if(stateflag)
						{
							var r=confirm("You have searched for the location outside this state in: "+res+"\n"+"Would you like navigate to the location searched for");
							if(r==true)
							{	
								sid.selectedIndex = stateindex;
								statechange(sid.value)
								testing(lat,lon);
								
								addGWLayer("lgeom_cb");
								document.getElementById("lgeom_cb").checked = true;
								//var geometry = feature.geometry;
								var coordinate = new OpenLayers.LonLat(lon, lat);
								var pixel = map.getPixelFromLonLat(coordinate);
								
								identifyLGEOMInfo('lgeom');
								lgeominfo.request(pixel);
								
							}
						}
						else
						{
							var r=confirm("You have searched for the location outside this state in: "+res+"\n"+"Ground Water Prospects informations is NOT avaiable for this state. Would you like navigate to the location searched for");
							if(r==true)
							{	
								sid.value = "";
								statechange(sid.value)
								testing(lat,lon);
							}
						}
					}
					else
					{
						if(stateflag)
						{
							sid.selectedIndex = stateindex;
							statechange(sid.value)
							testing(lat,lon);
								
							addGWLayer("lgeom_cb");
							document.getElementById("lgeom_cb").checked = true;
							//var geometry = feature.geometry;
							var coordinate = new OpenLayers.LonLat(lon, lat);
							var pixel = map.getPixelFromLonLat(coordinate);
								
							identifyLGEOMInfo('lgeom');
							lgeominfo.request(pixel);
						}
						else
						{
							var r=confirm("Ground Water Prospects informations is NOT avaiable for this state: "+res+"\n Would you like navigate to the location searched for");
							if(r==true)
							{	
								sid.value = "";
								statechange(sid.value)
								testing(lat,lon);
							}
						}
					}
				}
			}
		}
		xmlhttp.open("GET","apptools/search/searchlatlon.php?lat="+lat+"&lon="+lon+"&s="+s,true);
		xmlhttp.send();
	}
	
	
	//End of State wise Search
	
	//Query
	function getQuery()
	{
		var x = document.getElementById("stateid");
		var s  = (x.options[x.selectedIndex].text).toUpperCase();
		
		load_video('#query_info','apptools/query/loadinfo.php?id='+s,'Query','605','500');
		$( "#query_info" ).dialog({ close: function( event, ui ) {}});
	}
	
	//Search and Zoom
	
	var res, tres, vres, statsres;
	var list, plist, glist, stable;
	var tflag = true;
	var tlist;
	
	
	
	function getDistrictList(st, sname)
	{
		var xmlhttp;
		if (window.XMLHttpRequest)
			xmlhttp=new XMLHttpRequest();
		else
			xmlhttp=new ActiveXObject("Microsoft.XMLHTTP");
		
		xmlhttp.onreadystatechange=function()
		{
			if (xmlhttp.readyState==4 && xmlhttp.status==200)
			{  
				res=xmlhttp.responseText;
				getDistricts(st, sname);
			}
		}
		xmlhttp.open("GET","apptools/query/getDistTaluk.php",true);
		xmlhttp.send();
	}
	
	
	function getDistricts(s, sname)
	{
		if(s != "" || s != "-")
		{
			var dist = JSON.parse(res);
			var state=sname;
			
			dlist = "";
			dlist +="<b>Select District:&nbsp;</b>";
			dlist +="<select id='districtlist' name='districtlist' onChange='getTaluk(\""+state+"\", this.value); zoomDistrict(\""+state+"\", this.value);' style='font-family:arial; font-size:9pt; width:180px;'>";
			dlist +="<option value='' selected='selected'> Select District </option>";
			
			for(i=0; i < dist.district.length; i++)
			{
				if((dist.district[i].state).toUpperCase() == state.toUpperCase())
				{	
					for(j=0; j < dist.district[i].distdata.length; j++)
						dlist +="<option value='"+dist.district[i].distdata[j]+"'>"+dist.district[i].distdata[j]+"</option>";
				}
			}
			
			dlist +="</select>";
			
			document.getElementById("districtdiv").innerHTML = dlist;
			document.getElementById("districtdiv").style.display = 'inline';
			
			document.getElementById("talukdiv").style.display = 'none';
		}
		else
		{
			document.getElementById("districtdiv").style.display = 'none';
			document.getElementById("talukdiv").style.display = 'none';
		}
	}
	
	function getTaluk(s, d)
	{
		if(s != '' && d != '')
		{
			var xmlhttp;
			if (window.XMLHttpRequest)
				xmlhttp=new XMLHttpRequest();
			else
				xmlhttp=new ActiveXObject("Microsoft.XMLHTTP");
			
			xmlhttp.onreadystatechange=function()
			{
				if (xmlhttp.readyState==4 && xmlhttp.status==200)
				{  
					tres=xmlhttp.responseText;
					getTalukList();
				}
			}
			var st = encodeURIComponent(s);
			var uri = "apptools/query/getTaluk.php?s="+st+"&d="+d;
			
			xmlhttp.open("GET", uri, true);
			xmlhttp.send();
		}
		else
		{
			document.getElementById("talukdiv").style.display = 'none';
		}
	}
	
	function getTalukList()
	{
		var taluk = JSON.parse(tres);
		
		tlist = "";
		
		tlist +="<b>Select Taluk:&nbsp;&nbsp;&nbsp;&nbsp;</b>";
		tlist +="<select id='taluklist' name='taluklist' onChange='zoomTaluk(\""+taluk.taluk[0].state+"\", \""+taluk.taluk[0].district+"\", this.value); getVillages(\""+taluk.taluk[0].state+"\", \""+taluk.taluk[0].district+"\", this.value);' style='font-family:arial; font-size:9pt; width:180px;'>";
		tlist +="<option value='' selected='selected'> Select Taluk </option>";
		
		
		for(i=0; i < taluk.taluk.length; i++)
		{
			for(j=0; j < taluk.taluk[i].taluk.length; j++)
				tlist +="<option value='"+taluk.taluk[i].taluk[j]+"'>"+taluk.taluk[i].taluk[j]+"</option>";
		}
		tlist +="</select>";
		
		document.getElementById("talukdiv").innerHTML = tlist;
		document.getElementById("talukdiv").style.display = 'inline';
	}
	
	
	function zoomDistrict(state, dist)
	{
		if(state!= "" &&  dist != "")
			getDistrictPoly(state, dist);
		else
			map.setCenter(new OpenLayers.LonLat(81.6, 22.5), 0);
	}
	
	function goDistrict()
	{
		var bnds = JSON.parse(bres);
		if(bnds.bounds.bounds && bnds.bounds.bounds != "")
		{		
			var bstr = bnds.bounds.bounds;
			bstr = bstr.substring(4, (bstr.length-1));
			bstr = bstr.split(",");
			var ll = bstr[0].split(" ");
			var ur = bstr[1].split(" ");
			var bounds = new OpenLayers.Bounds(ll[0],ll[1],ur[0],ur[1]);
			map.zoomToExtent(bounds, true);
		}
	}
	
	function getBounds(s, d)
	{
		if(s != '' && d!= '')
		{
			var xmlhttp;
			if (window.XMLHttpRequest)
				xmlhttp=new XMLHttpRequest();
			else
				xmlhttp=new ActiveXObject("Microsoft.XMLHTTP");
			
			xmlhttp.onreadystatechange=function()
			{
				if (xmlhttp.readyState==4 && xmlhttp.status==200)
				{  
					bres=xmlhttp.responseText;
					goDistrict();
				}
			}
			xmlhttp.open("GET","apptools/summary/getBounds.php?s="+s+"&d="+d,true);
			xmlhttp.send();
		}
		else
		{
			document.getElementById("districtdiv").style.display = 'none';
			document.getElementById("talukdiv").style.display = 'none';
		}
	}
	
	function getDistrictPoly(s, d)
	{
		if(s != '' && d!= '')
		{
			var xmlhttp;
			if (window.XMLHttpRequest)
				xmlhttp=new XMLHttpRequest();
			else
				xmlhttp=new ActiveXObject("Microsoft.XMLHTTP");
			
			xmlhttp.onreadystatechange=function()
			{
				if (xmlhttp.readyState==4 && xmlhttp.status==200)
				{  
					bres=xmlhttp.responseText;
					distZoomNew(bres);
				}
			}
			
			var st = encodeURIComponent(s);
			var uri = "apptools/query/getDistrictsPoly.php?s="+st+"&d="+d;
			
			xmlhttp.open("GET",uri,true);
			xmlhttp.send();
		}
	}
	
	var distzoom_counter=0;
	var vectors1;
	
	function distZoomNew(bres)
	{
		distzoom_counter=1;
		if (vectors1)
		{
			vectors1.removeAllFeatures();
				map.setLayerIndex(vectors1, 999);
		}
		else 
		{
			var styleMap = new OpenLayers.StyleMap(OpenLayers.Util.applyDefaults(
					{strokeColor: "#000000",
					strokeOpacity: 1,
					strokeWidth: 3,
					fillColor: "#FFFFFF",
					
					fontSize: "14px",
					fontFamily: "Courier New, monospace",
					fontWeight: "bold",
					fillOpacity: 0.1},
					OpenLayers.Feature.Vector.style["vectors1"]));
					vectors1 = new OpenLayers.Layer.Vector("Vector Layer", {styleMap: styleMap});
					map.addLayer(vectors1);
		}

		
		
		var poly = JSON.parse(bres);
		var distpoly = poly.poly.poly;
		
		parser = new OpenLayers.Format.WKT();
		var geometry = parser.read(distpoly);
		var features = parser.read(distpoly);
		
		var bounds;
		if(features) 
		{
			if(features.constructor != Array) {
				features = [features];
			}
			for(var i=0; i<features.length; ++i) {
				if (!bounds) {
					bounds = features[i].geometry.getBounds();
				} else {
					bounds.extend(features[i].geometry.getBounds());
				}

			}
			vectors1.addFeatures(features);
			map.zoomToExtent(bounds);
		} 
	}

	function zoomTaluk(st, dt, tk)
	{
		if(st!= "" &&  dt != "" && tk != "")
		{
			getTalukPoly(st, dt, tk);
		}
		else
			map.setCenter(new OpenLayers.LonLat(81.6, 22.5), 0);
	}
	
	
	function getTalukPoly(s, d, t)
	{
		if(s != '' && d!= '' && t!= "")
		{
			var xmlhttp;
			if (window.XMLHttpRequest)
				xmlhttp=new XMLHttpRequest();
			else
				xmlhttp=new ActiveXObject("Microsoft.XMLHTTP");
			
			xmlhttp.onreadystatechange=function()
			{
				if (xmlhttp.readyState==4 && xmlhttp.status==200)
				{  
					bres=xmlhttp.responseText;
					distZoomNew(bres);
				}
			}
			
			var st = encodeURIComponent(s);
			var uri = "apptools/query/getTalukPoly.php?s="+st+"&d="+d+"&t="+t;
			
			xmlhttp.open("GET",uri,true);
			xmlhttp.send();
		}
	}
	
	function getVillages(s, d, t)
	{
		if(s != '' && d!= '' && t!= "")
		{
			
		}
	}
	
	//Login
	function reloadlogin_afterlogout()
	{
		bhuvanusername = "empty";
		
		document.getElementById("loggedindiv").innerHTML = "<b>  Welcome User &nbsp;&nbsp; </b>";
		document.getElementById("logindiv").innerHTML = '<b><a href="#" title="Way to portal login" alt="login" Onclick="load_video(\'#LoginFrame\',\'apptools/login/loginFrame.php\',\'Login\',\'900\',\'700\');" style="font-family: Arial; font-size: 11px; color: darkblue">Login</a></b>';
		$("#LogoutFrame").dialog("close");
		
		//location.reload();
		document.getElementById('legendtd').style.display='none';
        document.getElementById('depthinfo').style.display='inline';
        
        if ($("#legenddiv")) 
            $("#legenddiv").dialog("close");
    }

	
	function reloadIndex()
	{
		$("#LogoutFrame").dialog("close");
		setTimeout(function(){window.location.replace("index.php");}, 3000);
	}
	
	function reloadlogin()
	{
		if (!(bhuvanusername == "unauthorised"))
		{
			document.getElementById("loggedindiv").innerHTML = " <b> Welcome " + bhuvanusername + "    "+" </b>&nbsp;";
			document.getElementById("logindiv").innerHTML = '<b><a href="#" title="Click here to logout" alt="logout" Onclick="load_video(\'#LogoutFrame\',\'apptools/login/logoutFrame.php\', \'Logout\',\'700\',\'700\');reloadlogin_afterlogout();" style="font-family: Arial; font-size: 11px; color: darkblue">Logout</a></b>';
		}
		$("#LoginFrame").dialog("close");
		
		getLegend();		
	}
	
	function checkLogin()
	{
		if (parent.bhuvanusername == "empty")
		{
			load_video('#LoginFrame','apptools/login/loginFrame.php','Login','900','700');
			return;
		}
	}
	
	function load_video(g, e, j, h, f) {
		$(function () {
			$(g).dialog({
				autoOpen: false,            
				width: h,  
				height:f,			
				position: [300, 125],
				close: function () {},
				zIndex: 3000,
				title: j
			});
			$(g).load(e.replace(/ /g, " ")).dialog("open");
		})
	}
	
	function load_logout(g, e, j, h, f) {
		$(function () {
			$(g).dialog({
				autoOpen: false,            
				width: h,  
				height:f,			
				position: [300, 125],
				close: function () { reloadIndex(); },
				zIndex: 3000,
				title: j
			});
			$(g).load(e.replace(/ /g, " ")).dialog("open");
		})
	}
	
	//End of Login
	var infodbox;
	
	function addInfo(con)
	{
		document.getElementById('infocontent').innerHTML=con;
		infodbox = $("#addinfo").dialog({
			autoOpen: false,
			resizable: false,
			width: 350,
			position:[400,100],
			close: function () {}				
		});
		infodbox.dialog("open");
	}
	
	function setLegend()
	{
		document.getElementById('legendtd').style.display='inline';
		document.getElementById('depthinfo').style.display='none';
	}
	
	function getLegend()
	{
		var xmlhttp;
		if (window.XMLHttpRequest)
			xmlhttp=new XMLHttpRequest();
		else
			xmlhttp=new ActiveXObject("Microsoft.XMLHTTP");
		
		xmlhttp.onreadystatechange=function()
		{
			if (xmlhttp.readyState==4 && xmlhttp.status==200)
			{  
				bres=xmlhttp.responseText;
				if(bres.trim() == "t")
				{
                    document.getElementById('legendtd').style.display='inline';
                    document.getElementById('depthinfo').style.display='none';
                }
                else
                {
					document.getElementById('legendtd').style.display='none';
                    document.getElementById('depthinfo').style.display='inline';
                }
			}
		}
		xmlhttp.open("GET","apptools/setLegend.php",true);
		xmlhttp.send();
	}
	
	function checkGWLayer()
	{
		var l = map.layers;
		
		for (var i = l.length ; i > 0; i--)
		{
			if(l[i-1].name == "GW_LGEOM")
			{
				if(msflag != 'h')
					admin_grouped.setVisibility(true);
				
				map.setLayerIndex(admin_grouped, 997);
			}
		}
	}
	
	function identifyLGEOMInfo(val)
	{
		if(val == "lgeom")
		{
			if((document.getElementById("lgeom_cb").checked))
			{
				if($('#lgeom_info').attr("src").match("info.png"))
				{
					$('#lgeom_info').attr("src","img/infono.png");
					getLGEOMFeatures();
					
					lgeominfo.activate();
				}
			}		
			else
				alert("Please Overlay Ground Water Prospects Layer");
		}
	}
	
	//DB Driven GWQ and GW10K Layers
	
	function resetGWLayers()
	{
		removeGWLayers();
		document.getElementById("gwqlayerscon").innerHTML="";
		document.getElementById("gwqlayersdiv").style.display = "none";
		
		document.getElementById("gw10klayerscon").innerHTML="";
		document.getElementById("gw10klayersdiv").style.display = "none";
	}
	
	
	function removeGWLayers()
	{
		var l = map.layers;
		for (var i = l.length ; i > 0; i--)
		{
			if ((l[i-1].name).match("GW_") == "GW_")  
			{
				
				if(swipe_layer && swipe_layer.name == l[i-1].name)
				{
					deactivate_swipe(); 
					swipe_layer = null;
				}
				
				map.removeLayer(l[i-1]);
			}
		}
		
		try {
			if($("#legenddiv").dialog( "isOpen" ))
				legend();	
		}
		catch(e) {}
		
		document.getElementById("swipe").style.display = 'none';
		
	}
	
	
	function getGWQLayers(scode)
	{
		if(scode != '')
		{
			var xmlhttp;
			if (window.XMLHttpRequest)
				xmlhttp=new XMLHttpRequest();
			else
				xmlhttp=new ActiveXObject("Microsoft.XMLHTTP");
			
			xmlhttp.onreadystatechange=function()
			{
				if (xmlhttp.readyState==4 && xmlhttp.status==200)
				{  
					document.getElementById("gwqlayerscon").innerHTML=xmlhttp.responseText;
					document.getElementById("gwqlayersdiv").style.display = 'inline';
				}
			}
			xmlhttp.open("GET","apptools/getGWQLayers.php?scode="+scode,true);
			xmlhttp.send();
		}
		else
		{
			document.getElementById("gwqlayerscon").innerHTML="";
			document.getElementById("gwqlayersdiv").style.display = "none";
		}
		
	}
	
	
	function getGW10KLayers(scode)
	{
		if(scode != '')
		{
			var xmlhttp;
			if (window.XMLHttpRequest)
				xmlhttp=new XMLHttpRequest();
			else
				xmlhttp=new ActiveXObject("Microsoft.XMLHTTP");
			
			xmlhttp.onreadystatechange=function()
			{
				if (xmlhttp.readyState==4 && xmlhttp.status==200)
				{  
					document.getElementById("gw10klayerscon").innerHTML=xmlhttp.responseText;
					document.getElementById("gw10klayersdiv").style.display = 'inline';
				}
			}
			xmlhttp.open("GET","apptools/getGW10KLayers.php?scode="+scode,true);
			xmlhttp.send();
		}
		else
		{
			document.getElementById("gw10klayerscon").innerHTML="";
			document.getElementById("gw10klayersdiv").style.display = "none";
		}
		
	}
	
	//GWQ and GW10K Layers
	
	function loadLayerGW(layername, url, grp)
	{
		// url = url.replace("https","http");
		
		if(url != "none" && grp != "0")
		{
			removeNoneLayer(grp);
			var nrcl = "GW_"+layername;
			var	nrclayer = new OpenLayers.Layer.WMS(nrcl, url, {
					layers: layername,
					transparent: true
				}, {
					format: "image/png", 
					isBaseLayer: false,
					transitionEffect:null
				});
			map.addLayer(nrclayer);
			
			swipe_layer=nrclayer;
		}
		else if(url != "none" && grp == "0")
		{
			var nrcl = "GW_"+layername;
			var	nrclayer = new OpenLayers.Layer.WMS(nrcl, url, {
					layers: layername,
					transparent: true
				}, {
					format: "image/png", 
					isBaseLayer: false,
					transitionEffect:null
				});
			map.addLayer(nrclayer);
			
			swipe_layer=nrclayer;
		}
		else
			removeNoneLayer(layername);
			
		try {
			if($("#legenddiv").dialog( "isOpen" ))
				legend();	
		}
		catch(e) {}	
			
	}

	function removeLayerGW(layername)
	{
		var l = map.layers;
		for (var i = l.length ; i > 0; i--)
		{
			if (l[i-1].name == "GW_"+layername)  
			{
				if(swipe_layer && swipe_layer.name == l[i-1].name)
				{
					deactivate_swipe(); 
					swipe_layer = null;
				}
				
				map.removeLayer(l[i-1]);
			}
		}
		
		try {
			if($("#legenddiv").dialog( "isOpen" ))
				legend();	
		}
		catch(e) {}
		
	}
	
	
	//For swipe
	var swipe_layer = null, swipe_control=null;
	
	function activate_swipe()
	{
		var iechk = getInternetExplorerVersion();
		if (iechk > -1)
		{
			alert("This function is not supported in Internet Explorer...Please use Mozilla/Chrome");	
		}
		else
		{
			deactivate_swipe();
			if(swipe_layer)
			{
				
				swipe_control = new OpenLayers.Control.Swipe(swipe_layer);
				map.addControl(swipe_control);
				swipe_control.activate();
			
			}
		}
	}
	
	function deactivate_swipe() {
		if (swipe_control) {	
			swipe_control.deactivate();
			map.removeControl(swipe_control);
			swipe_control=null;        
		}
	}
	
	function getInternetExplorerVersion() 
	{
		var rv = -1; // Return value assumes failure.
		if (navigator.appName == 'Microsoft Internet Explorer')
		{
			var ua = navigator.userAgent;
			var re  = new RegExp("MSIE ([0-9]{1,}[\.0-9]{0,})");
			if (re.exec(ua) != null)
				rv = parseFloat( RegExp.$1 );
		}
		return rv;
	}
	//End of swipe
	
	
	//code for right click //29-10-15
 	OpenLayers.Control.Click2 = OpenLayers.Class(OpenLayers.Control, {                
		defaultHandlerOptions: {
			'single': true,
			'double': false,
			'pixelTolerance': 0,
			'stopSingle': false,
			'stopDouble': false
		},
		initialize: function(options) {
			this.handlerOptions = OpenLayers.Util.extend(
				{}, this.defaultHandlerOptions
			);
			OpenLayers.Control.prototype.initialize.apply(
				this, arguments
			); 
			this.handler = new OpenLayers.Handler.Click(
				this, {
					'click': this.onClick
				}, this.handlerOptions
			);
		}, 
		onClick: function(e) {
			var lonlat = map.getLonLatFromPixel(e.xy);
			var url = "/2dresources/user_content/addContentFramenew.php?x="+lonlat.lat+"&y="+lonlat.lon;			
			if(clickflag == 1)
			{
				
				var x=document.getElementById("pdataform");
				var y=(x.contentWindow || x.contentDocument);
				if (y.document)
					y=y.document;
				
				y.getElementById("latitude").value = lonlat.lat;
				y.getElementById("longitude").value = lonlat.lon;
				
				y.getElementById('info').innerHTML='<span  style="color:#FF0000; font-family:Arial, Helvetica, sans-serif; font-size:11px; font-weight:bold;">On Submitting you are Agreeing to the Policies and the Added Content will be visible after Validation</span>';
			}
			else
			{	
				clickflag = 1;
				loadaddcontent("#addcontent", url, "Add Content", "390", "520");
			}
			addmarker(lonlat.lat,lonlat.lon);
		},
		
		CLASS_NAME: "OpenLayers.Control.Click2"
	});
	
	//Identify Info

	var idinfo,idpopup=0;
	var idinfoid=0;
	
	function identifyinfo(url, layername, id)
	{
		// url = url.replace("https","http");
		
		if(idinfoid!=0)
			removeidentifyinfo();

		if($('#identify'+id).attr("src").match("infono.png"))
		{
			removeidentifyinfo();
			$('#identify'+id).attr("src","img/info.png");
				idinfoid=0;
			return;
		}
		
		var layer="";
		for (var b = map.layers, c = 1, length=b.length; c < length; c++) 
			if(b[c].name=='GW_'+layername)
				layer=b[c];
			
		if(idinfo)
			map.removeControl(idinfo);
		
		if(layer=="")
		{
			alert("Please first overlay the layer");
			return;
		}
		
		if(layer.getVisibility() == false)
		{
			alert("Please first overlay the layer");
			return;
		}

		idinfo = new OpenLayers.Control.WMSGetFeatureInfo({	
			layers:[layer],
			url:url.replace("gwc/service/",""),
			layerUrls:[url],							
			title: 'Identify features by clicking',			
			queryVisible: true,		
			maxFeatures:1,					
			eventListeners: {			
				getfeatureinfo: function(evt)
				{
					if(idpopup)
						map.removePopup(idpopup);
		
					idpopup=0;
					idpopup = new OpenLayers.Popup.FramedCloud("chicken",  map.getLonLatFromPixel(evt.xy), new OpenLayers.Size(45,45), "<div style='font-size:1.5em' ><center>"+evt.text+ "</div>", null, true);		
					map.addPopup(idpopup);
				}
			}
		});		
				
		map.addControl(idinfo);
		idinfo.activate();
		$('#identify'+id).attr("src","img/infono.png");
		if(idinfoid!=0)
			$('#identify'+idinfoid).attr("src","img/info.png");
		idinfoid=id;
	}

	function removeidentifyinfo()
	{
		idinfo.deactivate();
		map.removeControl(idinfo);
	}	
	
	//Added this for Closing Search list issue
	function closesearch()
	{
		var k=document.getElementById("live");
		k.innerHTML='';
		k.style.display = "none";
		k=document.getElementById('Val');
		k.value='';
		k.focus();
	}