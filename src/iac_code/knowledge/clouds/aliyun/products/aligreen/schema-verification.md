# 资源 schema 核实与结构校验

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页给出 `ALIYUN::Aligreen::BizType` 与 `ALIYUN::Aligreen::Callback` 的字段核实顺序、已知截断点、瞬时故障重试口径与离线结构校验口径。

## 何时需要核实

先用主入口、[业务场景专题](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)、[回调专题](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)、[变更迁移专题](knowledge://clouds/aliyun/products/aligreen/biztype-change-migration.md)和随任务提供的离线官方 schema 摘要完成选型与属性、枚举、长度、输出及变更路径核对。出现以下情况再查询官方定义：

- 摘要中字段缺失或描述被截断（见下方“已知需查证的截断点”）。
- 需要确认摘要未覆盖的关联字段、条件必填项或版本差异。
- 任务必需但本页与专题未给出依据的字段；仍无法确认的，在交付说明中如实列出未确认项，不臆造参数值、产品支持范围或云端部署结果。

## 查询入口

- 属性定义：调用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<完整资源类型>"})`，如传入 `ALIYUN::Aligreen::Callback`，确认必填性、类型、`AllowedValues`、`Length` 与可用输出。
- 语义或枚举补充：用 `aliyun_doc_search`（ROS 传 `category_id=28850`），或直接查阅官方文档：[BizType 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)、[Callback 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)、[CreateBizType API（行业分类取值）](https://help.aliyun.com/document_detail/210982.html)。
- 栈更新处置：变更已上线场景涉及不可更新属性时，ROS 栈更新的实际处置（报错拒绝、触发替换还是要求重建）离线依据未给出结论，用 `aliyun_doc_search` 检索 ROS 更新资源栈（UpdateStack）官方文档核实；允许更新判定与旧场景保护顺序见[变更迁移专题](knowledge://clouds/aliyun/products/aligreen/biztype-change-migration.md)，核实前不宣称云端替换或删除结果。
- 来源 URL 仅记录出处，离线环境下不联网抓取。

## 已知需查证的截断点

离线摘要中以下描述被截断，只给出查询入口，不在正文推断缺失细节：

- `IndustryInfo` 的完整行业分类枚举：见 [CreateBizType API 文档](https://help.aliyun.com/document_detail/210982.html)，摘录未给出完整取值，不得当作校验白名单。
- `Description` 的长度上限：以官方资源 schema 或 `GetResourceType` 为准。

## 瞬时故障重试

- ROS `GetResourceType` 返回“暂时不可用”等状态失败，或文档搜索遇到网络/DNS 瞬时错误（如域名解析失败）时：短暂等待后对同一调用重试一次。
- 仍失败则如实报告临时故障，基于已确认的离线知识继续编写，并在交付说明中列出未确认项；文档搜索失败可改用本页引用的官方文档 URL。
- 不得把查询失败当作 API 不支持，也不得因此臆造字段、取值或产品支持范围。

## 离线结构校验口径

对生成的 ROS 原生 JSON 模板至少核对：

- 模板为合法 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`；资源类型使用完整名称 `ALIYUN::Aligreen::BizType`、`ALIYUN::Aligreen::Callback`，所用属性直接位于该资源 `Properties` 下。
- 必填属性齐全且显式写入（含等于服务默认值的 `CiteTemplate: false`；`CiteTemplate: true` 时 `IndustryInfo` 已提供）；类型、枚举、列表长度与字符数上限符合官方 schema 及对应专题的规则。
- 参数类型与属性类型匹配：boolean 属性对应 `Boolean` 参数、list 属性对应 `Json` 参数或字面量数组、string 属性对应 `String` 参数，不用 `String` 参数承载列表。
- 必填输入靠不提供 `Default` 表达：无默认值的参数在创建资源栈时必须传入取值，否则 ROS 报错；`Required` 仅影响前端展示、不参与参数校验（[ROS Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)），用户未明确要求前端展示效果时，不要在参数定义中添加 `Required` 键。
- `Ref` 目标为已声明资源、已声明参数或支持的 ROS 伪参数（以 ROS 官方模板语法为准）；`Fn::GetAtt` 第一个元素为已声明资源的逻辑 ID，参数或伪参数不能作为被取属性的资源，第二个元素在该资源官方输出列表内（清单见对应专题；`BizTypeImport` 只能输入，`CallbackId` 只能输出）。
- 逐个资源核对输入绑定与下游引用：经参数承载的属性，其 `Ref` 指向为该资源该属性声明的参数，参数类型与取值约束对应本属性；同栈多个资源（含同类型多场景）时不得误用另一资源属性的输入参数，引用其他资源的下游配置逐处核对指向。输出要读取资源实际返回的属性时，用 `Fn::GetAtt` 指向该资源，不以 `Ref` 输入参数替代返回值。
- 仅包含用户要求的资源与输出，不擅自添加可选默认值或未要求的元数据。

## 校验边界

以上属于模板生成与离线核对；离线校验通过不代表云端部署、库存、权限或运行时健康已验证，交付时不做此类宣称。
