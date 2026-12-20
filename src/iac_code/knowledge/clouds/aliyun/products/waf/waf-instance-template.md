# WAF 3.0 实例模板属性与输出核对

返回 [Web应用防火墙（WAF）产品入口](knowledge://clouds/aliyun/products/waf/waf.md)。

本页适用于已确定使用 `ALIYUN::WAF3::Instance`，且调用方给出完整字段清单后生成或核对模板。清单完整且无冲突时，本页即模板核对终点；不要因字段名进入购买、防护或复用专题。产品选型、计费与售卖见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)；复用已有实例见[WAF 3.0 实例复用与栈生命周期](knowledge://clouds/aliyun/products/waf/waf-instance-reuse.md)。属性与输出依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance)。

## 属性结构与类型

- ROS 原生模板的顶层版本键固定为 `ROSTemplateFormatVersion`，值为 `"2015-09-01"`；不要写成 `FormatVersion` 等非 ROS 键名。模板示例见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance)。
- 已核实属性均位于 `Properties` 顶层，为扁平结构，不含嵌套配置对象或列表项；未列字段先查官方 schema，不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 仅 `PayType`、`Region` 必填，其余已列属性可选。类型分组：string 为 `PayType`、`Region`、`PeriodUnit`、`WafVersion`；integer 为 `Period`、`LogStorage`、`QpsExtension`、`ElasticQps`、`AdditionalProtectionNodes`、`DomainsExtension`、`ExclusiveIPAddress`、`TrafficBillingProtectionThreshold`；boolean 为 `ApiSecurity`、`AutoPay`、`AutoRenew`、`BotWebProtection`、`BotAppProtection`、`FraudDetection`、`IgnoreExisting`、`IntelligentLoadBalancing`、`LogService`。
- 经参数传入时，参数 `Type` 与属性类型一致：boolean 用 `Boolean`、integer 用 `Number`、string 用 `String`。已核实清单中没有对象/列表；若调用方或官方 schema 另给出对象/列表，参数用 `Json`，不要压缩成字符串（[官方 Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- `AllowedValues` 只写调用方逐项指定的取值限制，或调用方明确要求镜像资源枚举时的完整清单；不要因 schema 存在枚举、范围或默认值而自动补写。
- 「无默认值的必填参数」由省略 `Default` 表达；`Required` 仅影响控制台前端必填展示，不参与参数校验，未要求时不添加。除调用方指定外，不补 `AssociationProperty`、Label、参数分组、`Conditions`、依赖、元数据或策略。
- 官方正文已列出的属性（含 `PayType`、`IgnoreExisting`、`Period`、`LogStorage`、`ElasticQps`）均标注「允许更新：否」，未列属性以官方完整属性表为准。不要假设配置变更可栈内原地完成；调整前查官方属性表或 ROS `GetResourceType` 确认替换/中断影响，存量生产栈先用更改集预览确认是否替换/删除实例并决定删除策略，见[复用专题「保护生产实例」](knowledge://clouds/aliyun/products/waf/waf-instance-reuse.md)。存量模板改 `PayType` 等计费属性的迁移决策与存量保护见[WAF 3.0 实例计费迁移与存量保护](knowledge://clouds/aliyun/products/waf/waf-instance-billing-migration.md)。

## 输出与引用

- 已确认可用输出仅 `InstanceId`，用 `{"Fn::GetAtt": ["<WAF3实例资源>", "InstanceId"]}` 读取，不要直接 `Ref` 资源或回显输入参数。
- 输入绑定与输出引用分开核对：`Properties` 中每个属性的 `Ref` 按调用方对该属性的显式绑定指向已声明的输入参数，不是资源逻辑 ID，也不因参数名与属性名相似而改绑；调用方未显式绑定的其余参数按其给出的命名规则核对，不套用另一资源的输入名。`Fn::GetAtt` 才从资源读取返回属性，第一项是目标资源逻辑 ID，第二项是该创建资源支持的输出（本资源仅 `InstanceId`）；不得把另一资源输入或只读查询返回项当作本资源输入/输出。仅供 `Conditions` 的开关不是业务属性输入，业务属性 `Ref` 不得指向它。
- 实例状态等只读信息按对应查询接口自身支持的返回属性核对，不能当作本创建资源的输出属性；清单不一致时先按同页官方示例或 `GetResourceType` 核实，不虚构输出。

## 失败分诊与查证顺序

- 字段/类型/引用错误在本页修正；唯一性报错先读复用专题；售卖、计费、版本或订阅冲突读购买专题；防护模块、容量与 API 安全授权读防护专题；旧版混写读旧版专题。
- 未列字段、默认值或冲突才查官方资源文档或 ROS `GetResourceType`（`ResourceType` 传 `ALIYUN::WAF3::Instance`）；不凭 API/SDK 推断 ROS 层级、枚举与默认值。已核实结论直接采用；查证入口、重复打开与重试上限按产品入口「按决策顺序查阅专题」第 7 条。
