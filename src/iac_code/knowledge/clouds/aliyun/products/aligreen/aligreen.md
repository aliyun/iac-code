# 内容安全 Aligreen

内容安全（Aligreen，产品线现为 [AI 安全护栏](https://help.aliyun.com/zh/product/28415.html)）面向 AI 应用与 UGC 内容提供合规审核与防护，覆盖图、文、音、视频与文档等多模态内容，提供内容审核、提示词攻击、敏感数据、模型幻觉、AI 鉴别等检测能力。用 ROS 编排本产品时，常见的是审核业务场景与审核结果回调两类配置。

## 资源选型与依赖

- `ALIYUN::Aligreen::BizType`：创建内容审核业务场景，让审核策略按业务场景区分，可导入行业模板或已有场景配置（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)）。需要按业务场景区分审核策略时才创建；已建场景仅 `Description` 允许更新，改名、切换行业模板、调整行业分类或更换导入来源不按原地更新设计。输出边界：`Fn::GetAtt` 仅返回 `BizTypeName`、`Description`、`CiteTemplate`、`IndustryInfo` 四项，引用场景名一律用 `BizTypeName`；`BizTypeImport` 只是创建输入、不能作为输出目标，也不要臆造场景 ID 等未列输出。复用、新建、导入、已建场景变更与输出引用排障见[创建与导入审核业务场景](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)。
- `ALIYUN::Aligreen::Callback`：配置审核结果回调，把机器审核或自助审核的结论推送到业务服务 URL（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)）。需要主动推送并由业务系统处置时才创建；业务侧只同步调用审核接口取结果的，无需本资源。首次接入且接收端需要验签时，先确认接收端已实现的算法，再在创建时显式选择 `CryptType`。已接入后迁移接收地址或调整通知配置时，四个必填字段按官方「允许更新」设计原地更新、不删除重建既有回调；`CryptType` 不可更新，且不可更新不等于已证明自动替换，算法迁移须先核实官方替换或重建路径。通知范围、回调地址、算法映射、已建回调迁移与省略属性边界见[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)。
- 官方属性定义未提供两类资源之间的绑定字段，也没有属性级强制依赖；两者可同栈并列声明，也可拆分到不同栈，不要为“绑定场景与回调”虚构字段。
- 两类资源的命名规则、列表枚举、长度上限、可写属性、允许更新的属性范围与 `Fn::GetAtt` 输出集合相互独立，不能互相套用。
- 查证顺序：入口与专题已按官方资源 schema 核对资源类型、必填属性、允许更新范围与 `Fn::GetAtt` 输出集合，已覆盖的结论直接采用，官方链接是出处而非必读前置；只有专题标为待核实的缺口（替换/重建与迁移语义、只读查询类型等）才需外部确认。外部检索暂不可用（如网络错误）时按已核对结论继续，未覆盖项标为待核实。
