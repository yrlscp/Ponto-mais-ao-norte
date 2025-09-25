from qgis.core import (
    QgsProject, QgsVectorLayer, QgsPointXY, QgsGeometry, 
    QgsFeature, QgsField, QgsFields, QgsWkbTypes
)
from PyQt5.QtCore import QVariant
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QComboBox, QPushButton, QMessageBox
)
from qgis.utils import iface

class VerticeNorteDialog(QDialog):
    def __init__(self, parent=iface.mainWindow()):
        super().__init__(parent)
        self.setWindowTitle("Encontrar Vértices Mais ao Norte")
        self.setMinimumWidth(400)
        self.layout = QVBoxLayout()
        
        # Seleção da camada
        self.layer_layout = QHBoxLayout()
        self.layer_label = QLabel("Selecione a camada de polígonos:")
        self.layer_combo = QComboBox()
        self.carregar_camadas()
        
        self.layer_layout.addWidget(self.layer_label)
        self.layer_layout.addWidget(self.layer_combo)
        
        # Botões
        self.button_layout = QHBoxLayout()
        self.ok_button = QPushButton("Processar")
        self.cancel_button = QPushButton("Cancelar")
        
        self.ok_button.clicked.connect(self.processar)
        self.cancel_button.clicked.connect(self.reject)
        
        self.button_layout.addWidget(self.ok_button)
        self.button_layout.addWidget(self.cancel_button)
        
        # Adicionar ao layout principal
        self.layout.addLayout(self.layer_layout)
        self.layout.addLayout(self.button_layout)
        self.setLayout(self.layout)
    
    def carregar_camadas(self):
        """Carrega apenas camadas de polígonos no combobox"""
        self.layer_combo.clear()
        self.camadas_poligonos = []
        
        for layer in QgsProject.instance().mapLayers().values():
            if (isinstance(layer, QgsVectorLayer) and 
                layer.geometryType() == QgsWkbTypes.PolygonGeometry):
                self.camadas_poligonos.append(layer)
                self.layer_combo.addItem(layer.name(), layer)
        
        if not self.camadas_poligonos:
            self.layer_combo.addItem("Nenhuma camada de polígonos encontrada")
            self.ok_button.setEnabled(False)
    
    def processar(self):
        """Processa a camada selecionada"""
        if not self.camadas_poligonos:
            QMessageBox.warning(self, "Aviso", "Nenhuma camada de polígonos disponível!")
            return
        
        layer = self.layer_combo.currentData()
        if not layer:
            QMessageBox.warning(self, "Aviso", "Por favor, selecione uma camada válida!")
            return
        
        try:
            self.criar_pontos_norte(layer)
            QMessageBox.information(self, "Sucesso", 
                                  "Camada de pontos criada com sucesso!")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Ocorreu um erro: {str(e)}")
    
    def criar_pontos_norte(self, layer):
        """Cria a camada de pontos com os vértices mais ao norte"""
        # Criar nova camada de pontos
        crs = layer.crs()
        fields = QgsFields()
        fields.append(QgsField("id_original", QVariant.Int))
        fields.append(QgsField("nome", QVariant.String))
        fields.append(QgsField("coord_y", QVariant.Double))
        fields.append(QgsField("coord_x", QVariant.Double))
        
        point_layer = QgsVectorLayer("Point?crs=" + crs.authid(), 
                                   f"vertices_norte_{layer.name()}", "memory")
        point_provider = point_layer.dataProvider()
        point_provider.addAttributes(fields)
        point_layer.updateFields()
        
        # Processar cada polígono
        features = []
        for polygon_feature in layer.getFeatures():
            geom = polygon_feature.geometry()
            
            # Obter nome do polígono se existir
            nome_campo = None
            for campo in ['nome', 'name', 'id', 'fid']:
                if campo in [field.name() for field in layer.fields()]:
                    nome_campo = campo
                    break
            
            nome_poligono = (polygon_feature[nome_campo] if nome_campo 
                           else f"Polígono_{polygon_feature.id()}")
            
            # Encontrar vértice mais ao norte
            northernmost_vertex = None
            max_y = -float('inf')
            
            # Extrair todos os vértices
            vertices = []
            if geom.isMultipart():
                for multi_polygon in geom.asMultiPolygon():
                    for polygon in multi_polygon:
                        for vertex in polygon:
                            vertices.append(vertex)
            else:
                for ring in geom.asPolygon():
                    for vertex in ring:
                        vertices.append(vertex)
            
            # Encontrar vértice com maior Y
            for vertex in vertices:
                if vertex.y() > max_y:
                    max_y = vertex.y()
                    northernmost_vertex = vertex
            
            if northernmost_vertex:
                # Criar ponto
                point_geom = QgsGeometry.fromPointXY(QgsPointXY(northernmost_vertex))
                point_feature = QgsFeature()
                point_feature.setGeometry(point_geom)
                point_feature.setAttributes([
                    polygon_feature.id(),
                    str(nome_poligono),
                    round(northernmost_vertex.y(), 6),
                    round(northernmost_vertex.x(), 6)
                ])
                features.append(point_feature)
        
        # Adicionar features à camada
        if features:
            point_provider.addFeatures(features)
            point_layer.updateExtents()
            
            # Adicionar ao projeto
            QgsProject.instance().addMapLayer(point_layer)
            
            # Zoom para a extensão da nova camada
            iface.mapCanvas().setExtent(point_layer.extent())
            iface.mapCanvas().refresh()

# Criar e exibir a dialog
dialog = VerticeNorteDialog()
dialog.exec_()