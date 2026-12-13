# 创建并发布服务目录产品版本

在阿里云 ROS 模板中使用 `ALIYUN::ServiceCatalog::ProductVersion`，为已存在的服务目录产品接入一版可部署模板时，采用本专题。本页覆盖该资源的模板编写与排查判断；其他部署模式的条件必选项以官方资源文档为准。产品级选型与入口见[服务目录 ServiceCatalog 产品入口](knowledge://clouds/aliyun/products/servicecatalog/servicecatalog.md)。

## 何时采用

- 产品已经存在，模板内容准备就绪，需要发布为新的产品版本，或在同一产品下维护多个可选版本。
- 需要把版本创建纳入 ROS 模板的参数化、条件化与输出管理，而不是只在控制台手工操作。
- 产品本身尚不存在时不适用：先创建产品并取得 `ProductId`。创建产品的资源类型不在本专题覆盖范围内。
- 仅需为已发布产品指定启动身份时，不使用本资源，改用[为产品组合配置启动约束](knowledge://clouds/aliyun/products/servicecatalog/configure-launch-constraint.md)。

## 依赖与前置条件

- `ProductId` 必填，指向已存在的产品。复用已有产品时，产品 ID 由调用方作为参数传入；若产品由同一 ROS 栈内其他资源创建，应引用其可用 ID 输出，并按需要显式声明依赖。
- `ProductVersionName` 必填，用于区分发布内容。官方摘录未给出命名规则，命名应服从企业版本管理策略，不把 URL、时间戳或环境名固化成通用规则。
- `TemplateType` 必填，须与 `TemplateUrl` 所指模板的实际类型一致。官方 schema 摘录列出 `RosStandardTemplate` 与 `RosTerraformTemplate`；选用 `RosTerraformTemplate` 时，模板内容还须满足 Terraform 与 ROS 集成要求，见 [ros/terraform-template.md](knowledge://clouds/aliyun/products/ros/terraform-template.md)。
- `TemplateUrl` 必填，应指向受信任且服务可获取的模板地址，不在 URL 中携带凭证；模板内部需要的敏感值由调用方在部署流程中提供。

## 配置判断

- `Active` 可选，boolean，用于显式控制版本激活状态；没有明确业务要求时不主动补齐。
- `Guidance` 可选，用于表达版本推荐或生命周期状态。官方 schema 摘录列出 `Default`、`Recommended`、`Latest`、`Deprecated`，其中 `Default` 表示不提供推荐信息且为默认值；其余取值语义以官方资源文档为准。
- `Description` 可选，长度为 1–128 个字符；仅在确有运维说明价值时填写。
- 调用方要求必填输入经无默认值的参数传入时，对 `ProductId`、`ProductVersionName`、`TemplateType`、`TemplateUrl` 对应参数不设 `Default` 即可在部署期强制传值；`Required` 等元数据仅在调用方明确要求时添加，官方示例的 `Required: true`、`Default: Null` 是示例写法，不构成 schema 要求。必填表达语义与更新保留规则见[为产品组合配置启动约束](knowledge://clouds/aliyun/products/servicecatalog/configure-launch-constraint.md)。
- 多环境发布先判断共享方式：同一产品下多个版本便于统一模板内容与版本演进；分别创建产品便于隔离授权、组合和生命周期，但需要分别维护产品 ID。
- 版本发布只是把模板接入产品；最终用户能否经产品组合启动，还取决于组合关联、授权与启动约束等配套条件。

## 输出与易错边界

- `Fn::GetAtt` 合法输出包括 `Active`、`CreateTime`、`Description`、`Guidance`、`ProductId`、`ProductVersionId`、`ProductVersionName`、`TemplateType`、`TemplateUrl`。引用规则见 [ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- `ProductVersionId` 是版本标识，常用于模板 Outputs；`ProductId` 也是合法输出，可回传所属产品 ID，不要与版本 ID 混用。
- 常见错误包括：`TemplateType` 与模板实际格式配错、在产品尚未存在时先行创建版本、把 `ProductVersionId` 当作 `ProductId` 复用，或把属于 `Constraint` 的 `Config` 写入本资源。
- 模板或 schema 校验通过不代表产品存在、URL 可访问或模板内容合法；失败时先核对产品 ID、URL 有效性、类型匹配与组合侧授权。
- 未覆盖字段或取值不确定时，查询[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-productversion)或 ROS `GetResourceType` 返回的 schema。

## 官方来源

- `ALIYUN::ServiceCatalog::ProductVersion` 资源 schema：https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-productversion
