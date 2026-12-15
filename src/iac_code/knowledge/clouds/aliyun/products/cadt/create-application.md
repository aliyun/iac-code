# 创建 CADT 应用

## 用途与依赖

`ALIYUN::BPStudio::Application` 依据已有 CADT 模板创建应用。模板必须已存在（CADT 预制模板或自助拖拽保存的模板），本类型不创建模板。三个必填属性均为 `Properties` 下的 String 标量，没有嵌套配置对象或列表项：

- `TemplateId`：应用所依赖的 CADT 模板 ID，体现应用对模板标识的依赖。
- `ImageUrl`：应用架构图片在 OSS 中的存储地址。
- `TopoUrl`：拓扑文件（Topo.json）在 OSS 中的地址。

字段与约束以[ALIYUN::BPStudio::Application 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bpstudio-application)为准。

## 取值来源：直接提供还是先查询

两种取值方式均有效，按调用方要求选择：

- 复用已有资源：调用方已给出稳定的模板 ID 与 OSS 地址（如跨栈复用、地址由外部流程维护）时，三个必填属性分别 `Ref` 已声明的 String 参数，不引入数据源。最短片段（逻辑 ID 与参数名均为占位符，交付时以调用方指定名称逐字替换，参数值由调用方提供）：

```json
"Properties": {
  "TemplateId": { "Ref": "TemplateIdParam" },
  "ImageUrl": { "Ref": "ImageUrlParam" },
  "TopoUrl": { "Ref": "TopoUrlParam" }
}
```

- 同栈先查询后创建：地址随模板变化、不希望硬编码时，用 `DATASOURCE::BPStudio::Template` 查询模板，应用通过 `Fn::GetAtt` 取其 `TemplateId`、`ImageUrl`、`TopoUrl`，建立对数据源的依赖，ROS 先查询再创建：

```json
"TemplateId": { "Fn::GetAtt": ["TemplateQuery", "TemplateId"] },
"ImageUrl": { "Fn::GetAtt": ["TemplateQuery", "ImageUrl"] },
"TopoUrl": { "Fn::GetAtt": ["TemplateQuery", "TopoUrl"] }
```

查询与刷新策略见[查询 CADT 模板](knowledge://clouds/aliyun/products/cadt/query-template.md)。调用方要求属性直接 `Ref` 参数或指定其他引用表达式时，逐项照写，不套用数据源写法。

## 可选属性决策

- `ApplicationName`（应用名称）：仅在需要自定义应用名称时填写。
- `ResourceGroupId`（资源组 ID）：仅在需要归入指定资源组时填写。
- 只补充调用方要求、必填或条件必填的属性，不主动补齐可选属性或默认值。调用方以文字明确指定的取值应落实到对应 ROS 属性并显式写入，即使等于服务默认值。

## 可回读的输出

- `Fn::GetAtt` 可取 `ApplicationId`、`ApplicationName`、`ImageUrl`、`ResourceGroupId`、`TemplateId`。
- 没有 `TopoUrl`、`TemplateName`、`CreateTime`、`Description` 输出；需要拓扑地址或模板名称时从数据源取。
- 应用 ID 用 `ApplicationId`；模板标识可用应用的 `TemplateId` 输出，或数据源的 `TemplateId` 输出。被取属性必须出现在对应资源的输出属性列表中。

## 易错边界

- 缺 `TemplateId`、`ImageUrl`、`TopoUrl` 任一项不满足 schema 约束。
- `ImageUrl`/`TopoUrl` 只是 OSS 地址字符串：不得虚构地址取值；对象是否存在、是否可访问需要云端确认。
- 从应用取 `TopoUrl`、或从数据源取 `ApplicationId`，都是不存在的输出。
- 按环境条件决定是否创建时，资源与输出的条件绑定见[按条件选择查询与部署](knowledge://clouds/aliyun/products/cadt/conditional-deploy.md)。
