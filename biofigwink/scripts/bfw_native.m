function bfw_native(stage)
% Run only inside a newly prepared BioFigWink folder.
s = jsondecode(fileread('job.json'));
A = readmatrix('samples.csv');
m = s.mode;
if strcmp(stage,'create')
    f=figure('Visible','off','Color','w','Units','centimeters',...
      'Position',[2 2 s.width_mm/10 s.width_mm/13]);
    ax=axes(f); hold(ax,'on');
    if strcmp(m,'spectrum') || strcmp(m,'timefrequency')
        n=s.window; step=n/2;
        w=0.5-0.5*cos(2*pi*(0:n-1)'/n);
        fr=(0:n/2)'*s.fs/n;
        for k=2:size(A,2)
            y=A(:,k);
            idx=(1:n)'+(0:step:length(y)-n);
            v=reshape(y(idx),size(idx));
            z=abs(fft((v-mean(v,1)).*w,[],1)).^2/(s.fs*sum(w.^2));
            z=z(1:n/2+1,:); z(2:end-1,:)=2*z(2:end-1,:);
            if strcmp(m,'timefrequency')
                tt=A(1,1)+(idx(1,:)-1+n/2)/s.fs;
                h=imagesc(ax,tt,fr,z); axis(ax,'xy');axis(ax,'tight');
                colormap(ax,parula(256)); cb=colorbar(ax);
                cb.Title.String=s.power; cb.Title.Interpreter='none'; cb.Title.FontSize=8;
            else
                h=plot(ax,fr,mean(z,2),'LineWidth',1.25);
            end
            h.Tag=s.names{k-1}; if ~strcmp(m,'timefrequency'), h.DisplayName=h.Tag; end
        end
    else
        for k=2:size(A,2)
            x=A(:,1);y=A(:,k);
            if strcmp(m,'trace')
                ix=find(diff(x)>s.gap);
                for j=fliplr(ix(:)')
                    x=[x(1:j);NaN;x(j+1:end)]; y=[y(1:j);NaN;y(j+1:end)];
                end
            end
            h=plot(ax,x,y,'LineWidth',1.1);
            if strcmp(m,'calibration')
                h.LineStyle='none';h.Marker='o';h.MarkerSize=5;
                h.MarkerFaceColor=h.Color;h.MarkerEdgeColor='none';
            end
            h.Tag=s.names{k-1};h.DisplayName=h.Tag;
        end
    end
    if size(A,2)>2
        legend(ax,'show','Interpreter','none','Box','off','Location','northoutside','Orientation','horizontal');
    end
    xlabel(ax,s.xlabel,'Interpreter','none');ylabel(ax,s.ylabel,'Interpreter','none');
    set(ax,'TickDir','out','FontName','Arial','FontSize',9,'Box','off','XColor','k','YColor','k');
    if isfield(s,'event_times')
        for j=1:numel(s.event_times)
            e=xline(ax,s.event_times(j),'--','Color',[.22 .22 .22],'LineWidth',.8);
            e.Tag=sprintf('bfwEvent%d',j);
            e.HandleVisibility='off';
        end
    end
    ax.Tag='bfwAxes';
    drawnow;savefig(f,'figure.fig');close(f);
elseif strcmp(stage,'check')
    f=openfig('figure.fig','new','invisible');
    ax=findobj(f,'Tag','bfwAxes');assert(isscalar(ax));
    assert(strcmp(ax.XLabel.String,s.xlabel)&&strcmp(ax.YLabel.String,s.ylabel));
    assert(strcmp(ax.XDir,'normal')&&strcmp(ax.YDir,'normal'));
    if isfield(s,'event_times')
        for j=1:numel(s.event_times)
            e=findall(ax,'Tag',sprintf('bfwEvent%d',j));
            assert(isscalar(e)&&abs(e.Value-s.event_times(j))<1e-10&&strcmp(e.Visible,'on'));
        end
    end
    if numel(s.names)>1
        lg=findobj(f,'Type','legend');
        assert(isequal(string(lg.String(:)),string(s.names(:))));
    end
    for k=1:numel(s.names)
        h=findobj(ax,'Tag',s.names{k});assert(isscalar(h));
        assert(strcmp(h.Visible,'on')); if ~strcmp(m,'timefrequency'), assert(strcmp(h.DisplayName,s.names{k})); else, cb=findobj(f,'Type','ColorBar');assert(strcmp(cb.Title.String,s.power));end
        if strcmp(m,'timefrequency')
            writematrix(h.CData,'power.csv');
            writematrix([h.XData(1) h.XData(end) h.YData(1) h.YData(end) ax.CLim],'extent.csv');
        else
            writematrix([h.XData(:),h.YData(:)],sprintf('series%d.csv',k));
        end
    end
    exportgraphics(ax,'figure.png','Resolution',450,'BackgroundColor','white');
    exportgraphics(ax,'figure.pdf','ContentType','vector','BackgroundColor','white');
    if ~verLessThan('matlab','25.1')
       exportgraphics(ax,'figure.svg','ContentType','vector','BackgroundColor','white');
    end
    meta=struct('release',version('-release'),'platform',computer,'names',{s.names},...
        'xlabel',ax.XLabel.String,'ylabel',ax.YLabel.String,'limits',[ax.XLim ax.YLim],'fonts',{listfonts});
    fid=fopen('reopened.json','w','n','UTF-8');fprintf(fid,'%s',jsonencode(meta));fclose(fid);close(f);
else
    error('Expected create or check')
end
end

