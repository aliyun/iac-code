# 内容安全 Aligreen

内容安全（Aligreen，产品线现为 [AI 安全护栏](https://help.aliyun.com/zh/product/28415.html)）面向 AI 应用与 UGC 内容提供合规审核与防护，覆盖图、文、音、视频与文档等多模态内容，提供内容审核、提示词攻击、敏感数据、模型幻觉、AI 鉴别等检测能力。用 ROS 编排本产品时，管理的是两类审核配置：审核业务场景与审核结果通知。

## 资源与核心选型

### ALIYUN::Aligreen::BizType：审核业务场景

`ALIYUN::Aligreen::BizType` 创建客户自定义的内容审核业务场景，让审核策略按业务场景区分（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)）。

- 需要按业务场景区分审核策略时才创建；复用云端已有场景时直接沿用其场景名称，不在模板中重复声明本资源。
- 想新建场景但沿用已有场景配置，用 `BizTypeImport` 导入（仍会新建场景）；想导入行业模板配置则设 `CiteTemplate: true`，并连带必填行业分类。
- 变更场景或修改既有模板（含尚未创建的草稿）：仅 `Description` 可原地更新，其余属性取值变化须新建场景并切换调用方引用，未请求的既有配置逐项原样保留；判定表、各路径最小差异保留清单、引用影响与旧场景保护顺序见[变更审核业务场景与既有场景保护](knowledge://clouds/aliyun/products/aligreen/biztype-change-migration.md)。
- 命名规则、字段联动、输入清单与同栈导入依赖见[创建与导入审核业务场景](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)。

### ALIYUN::Aligreen::Callback：审核结果回调

`ALIYUN::Aligreen::Callback` 配置审核结果的消息通知，把机器审核或自助审核的结论推送到业务服务 URL（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)）。

- 需要把审核结果主动推送给业务系统处置时才创建；业务侧只同步调用审核接口取结果的，无需回调资源。
- 结果通知的主要前提：按实际接入的审核方式与处置流程选定通知类型和审核结论两组列表（均为必填、非空的枚举字符串数组），并提供能接收内容安全回调请求的业务 URL；地址可达性与回调联调属部署后验证。可选签名算法 `CryptType` 仅在任务明确要求时写入，未要求时不添加该属性及其输入参数。
- 调整已上线回调的常用判断：地址、名称、通知类型与结论列表均可原地更新，仅签名算法 `CryptType` 不允许更新，切换算法按新建回调并切换接收方处理。命名规则、枚举与长度、验签算法口径、逐项变更判定与验签失败排查见[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)。

## 资源依赖与通用能力

- 两资源的属性均直接位于 `Resources.<逻辑ID>.Properties` 下，无嵌套配置对象，不要凭 API/SDK 参数名推断 ROS 层级。
- 按官方属性定义，两资源的属性互不引用，无属性级强制依赖，可同栈并列声明，也可拆分到不同栈，不要为“绑定场景与回调”虚构关联字段。`DependsOn`、`Condition`/`Fn::Equals` 条件创建属 ROS 通用能力，仅在任务明确要求时使用，不要把某个场景的环境开关推广为产品约束。

## 字段核实与边界

本页与专题只保留会改变设计、配置或排查结论的约束；字段缺失、摘录截断或涉及版本差异时，按[资源 schema 核实与结构校验](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查询 ROS `GetResourceType` 与官方文档并处理瞬时故障，不臆造取值。文中来源 URL 仅记录出处，离线环境下不联网抓取。

本页与专题只支撑模板生成与离线核对；离线核对通过不代表云端部署、权限、库存或运行时健康已验证，交付时不做此类宣称。
