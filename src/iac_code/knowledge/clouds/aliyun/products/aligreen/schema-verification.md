# 资源 schema 核实与版本差异

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页用于字段、枚举、条件必填、更新能力或输出名称缺少完整依据时的查询决策；创建、变更与排查规则分别在对应专题中，未列出的属性以官方资源 schema 为准。

## 何时核实

- 需要采用入口或专题未覆盖的字段、枚举、条件必填项或更新能力。
- 现有说明标注取值、描述或更新处置不完整。
- 不同官方文档、工具口径或资源版本出现冲突。
- 已上线变更涉及不可更新属性，需要确认 ROS 更新资源栈的实际处置。
- 需要确认多个配置来源组合使用的生效行为（如同时导入旧场景配置并引入行业模板）。

核实结果只采用与目标 ROS 资源对应的官方定义；不要用 Terraform、API 或 SDK 的参数口径替代 ROS schema，也不要把某个部署工具的行为推广为产品约束。

## 查询顺序与离线重试

- 查询顺序：先用本产品入口与对应专题已核实的官方口径；仍缺字段、枚举或更新处置时，再按“查询入口”用 ROS `GetResourceType` 或对应官方文档核对，不要先遍历全部专题。
- 离线重试：官方 URL 仅记录出处，离线环境不把联网抓取当作必经步骤。一次域名解析或网络抓取失败不改变已核实结论，不重复请求同一链接；仍缺依据时保留未确认项。

## 查询入口

- 资源字段：调用 ROS `GetResourceType`，`ResourceType` 传入完整名称 `ALIYUN::Aligreen::BizType`、`ALIYUN::Aligreen::Callback` 或 `ALIYUN::Aligreen::AuditCallback`，核对必填性、类型、`AllowedValues`、`Length`、允许更新与返回属性。
- 官方正文：[BizType 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)、[Callback 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)、[AuditCallback 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback)、[CreateBizType API（行业分类取值）](https://help.aliyun.com/document_detail/210982.html)。
- 栈更新处置：涉及不可更新属性时，检索 ROS 更新资源栈（UpdateStack）官方文档，确认报错拒绝、触发替换还是要求重建；核实前不推断结果。

## 已知需查证的截断点

以下点离线依据不完整，只给出查询入口，不在正文推断缺失细节：

- `IndustryInfo` 的完整行业分类枚举：以 [CreateBizType API 文档](https://help.aliyun.com/document_detail/210982.html) 为准，摘录未给出完整取值，不得当作校验白名单。
- `Description` 的长度上限：以 BizType 官方资源 schema 或 `GetResourceType` 为准。
- 审核结果回调 `ALIYUN::Aligreen::Callback` 的 `CryptType` 完整描述与未显式配置时的默认算法：官方摘录仅确认取值 `0`、`1` 且不可更新；以 [Callback 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback) 或 `GetResourceType` 为准，不推断默认值。审计回调的 `CryptType` 是另一套定义，见 [AuditCallback 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback)。
- `BizTypeImport` 与 `CiteTemplate: true`（连同 `IndustryInfo`）同时设置时的叠加顺序或覆盖关系：官方摘录仅分别定义两类来源，未说明组合语义；以 [BizType 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)、[CreateBizType API](https://help.aliyun.com/document_detail/210982.html) 与 ROS `GetResourceType` 核对，仍未说明时经阿里云官方支持渠道确认后再部署，不宣称组合必然成功或某一方覆盖另一方；组合输入核对见[创建与导入审核业务场景](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)。
- ROS 更新资源栈对不可更新属性的实际处置：以 UpdateStack 官方文档为准；业务上的新建切换保护顺序见对应变更专题。

## 判断边界

- 摘录或样例只覆盖部分取值时，只能称为常见示例，并链接官方完整定义；不得写成完整枚举、校验白名单或默认值。
- 输入属性与返回属性分别核对：`BizTypeImport` 只能作为输入，`CallbackId` 只能作为返回属性；`AuditCallbackName` 既是输入属性也是返回属性，`ALIYUN::Aligreen::AuditCallback` 的官方返回清单不含 ID。完整清单分别见[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)与[变更审计回调与既有配置保护](knowledge://clouds/aliyun/products/aligreen/auditcallback-change-migration.md)。
- 离线核对仅确认文档与模板口径，不代表云端部署、权限、通知投递、联调或验签已通过，交付时不做此类宣称。
