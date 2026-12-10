# 查询 CADT 模板

## 用途

`DATASOURCE::BPStudio::Template` 按 `TemplateId` 只读查询已有 CADT 模板的详情，返回模板元数据，不创建云资源，也不会创建模板。适合只读核对模板，或为创建应用取回模板标识与 OSS 文件地址。需要真正落地应用时改用 `ALIYUN::BPStudio::Application`，见[创建 CADT 应用](knowledge://clouds/aliyun/products/cadt/create-application.md)。

## 查询条件与返回值的取用

- `Properties.TemplateId`（String，必填）是查询条件，指向一个已存在的 CADT 模板；通常 `Ref` 调用方提供的 String 参数，不预设默认值。最短片段（占位符名交付时逐字替换）：

```json
"TemplateQuery": {
  "Type": "DATASOURCE::BPStudio::Template",
  "Properties": { "TemplateId": { "Ref": "TemplateIdParam" } }
}
```

- 输入 `TemplateId` 与输出 `TemplateId` 同名但含义不同：前者是查询条件，后者是查询结果，可作为应用的模板标识来源；写引用时必须指明目标资源逻辑 ID。
- `Fn::GetAtt` 可取 `TemplateId`、`TemplateName`、`Description`、`CreateTime`、`ResourceGroupId`、`ImageUrl`、`TopoUrl`。其中 `ImageUrl`、`TopoUrl` 就是该模板在 OSS 中的图片与拓扑地址，可直接作为应用同名必填属性的来源，无需硬编码；应用侧写法见[创建 CADT 应用](knowledge://clouds/aliyun/products/cadt/create-application.md)。
- 数据源没有 `ApplicationId`、`ApplicationName` 输出，不要从数据源取应用侧字段。

字段与输出以[DATASOURCE::BPStudio::Template 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-bpstudio-template)为准。

## 栈更新时是否刷新查询结果（RefreshOptions）

- 可选属性，AllowedValues 仅 `Always`、`Never`；`Never` 表示更新栈时不刷新数据源。写入其他取值不合规。
- 只在调用方要求显式控制刷新行为时写入，不主动补默认值。默认值与 `Always` 的完整语义未在离线官方材料中给出；需要依赖默认行为时，先查 ROS `GetResourceType` 或官方文档确认，不得臆断取值。

## 易错边界

- 缺 `TemplateId` 不满足 schema 约束。
- 查询成功只说明本次读取返回结果，不代表应用已部署、资源库存充足或部署权限完备；模板不存在或查询无权限属于云端事实，离线结构校验发现不了。
- 按环境条件决定是否查询时，资源与输出的条件绑定见[按条件选择查询与部署](knowledge://clouds/aliyun/products/cadt/conditional-deploy.md)。
