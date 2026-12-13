# 云速搭 CADT（BPStudio）

云速搭 CADT（Cloud Architect Design Tools）是阿里云的自助式云架构管理产品：提供预制应用架构模板，支持拖拽定义云上架构、自动化部署资源，并对架构方案的成本、部署、运维、回收做全生命周期管理（[什么是云速搭 CADT](https://help.aliyun.com/zh/cadt/product-overview/what-is-cadt)、[产品文档](https://help.aliyun.com/zh/cadt/)）。架构设计与模板制作在 CADT 侧完成；以下 ROS 资源消费已有模板，不创建模板本身：

- `ALIYUN::BPStudio::Application`：依据已有 CADT 模板创建应用（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bpstudio-application)）。
- `DATASOURCE::BPStudio::Template`：按 `TemplateId` 只读查询已有模板详情，不创建云资源（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-bpstudio-template)）。

## 核心选型

按调用方已掌握的信息与交付目标选择组合，具体配置判断见对应专题：

- 已持有模板 ID 与 OSS 图片、拓扑地址，或调用方要求参数直接提供 → 仅用 Application，必填属性 `Ref` 参数，无需数据源。见[创建 CADT 应用](knowledge://clouds/aliyun/products/cadt/create-application.md)。
- 只有模板 ID，需要取回模板的 `ImageUrl`/`TopoUrl`，或先确认模板可读 → 先用数据源查询，Application 再 `Fn::GetAtt` 引用其输出，避免硬编码 OSS 地址。见[查询 CADT 模板](knowledge://clouds/aliyun/products/cadt/query-template.md)。
- 只需读取模板元数据（名称、描述、创建时间、资源组等）、不部署 → 仅用数据源。见[查询 CADT 模板](knowledge://clouds/aliyun/products/cadt/query-template.md)。
- 需要按环境或分支决定是否查询、是否创建 → String 参数加 `Conditions` 绑定，在同一份模板内控制。见[按条件选择查询与部署](knowledge://clouds/aliyun/products/cadt/conditional-deploy.md)。
- 字段含义、默认值或枚举语义无法确认，或出现引用、条件报错 → 见[确认字段与排查引用错误](knowledge://clouds/aliyun/products/cadt/troubleshooting.md)。

直接提供参数与先查询后创建均为有效写法，按调用方要求选择，不要把某种场景选择推广为产品全局限制。

## 关键约束

- Application 必填 `TemplateId`、`ImageUrl`、`TopoUrl`（后两者为 OSS 地址字符串）；数据源必填 `TemplateId`。均为 String 标量，缺任一必填项不满足 schema。可选属性只在调用方要求或启用条件满足时写入，取舍见对应专题。
- 两资源的 `TemplateId` 作用不同（创建依赖 vs 查询条件），`Fn::GetAtt` 输出集合不可互换：Application 没有 `TopoUrl` 输出，回读拓扑地址须经数据源；数据源没有 `ApplicationId`、`ApplicationName` 输出。
- 两个类型都不创建 CADT 模板，也不校验 OSS 对象是否存在或可访问；模板与 OSS 文件属于外部前提。
- 离线结构校验通过不代表部署、库存或权限已验证；云端校验须另行通过 ROS `ValidateTemplate` 执行。校验清单、字段确认顺序与工具失败处置见[确认字段与排查引用错误](knowledge://clouds/aliyun/products/cadt/troubleshooting.md)。
