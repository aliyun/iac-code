# 创建或复用云SSO目录

返回[云SSO产品入口](knowledge://clouds/aliyun/products/cloudsso/cloudsso.md)。本专题面向“创建新目录还是复用既有目录”的决策，并说明 `ALIYUN::CloudSSO::Directory` 的命名、地域、依赖与条件创建判断；完整字段定义以[官方资源schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-directory)为准。

## 何时创建或复用

- 目录是云SSO的实例与资源容器，使用云SSO必须先有目录；用户、用户组等云SSO资源都在目录内维护。一个企业管理账号只能创建一个目录（[创建云SSO目录](https://help.aliyun.com/zh/cloudsso/user-guide/create-the-cloudsso-directory)）。
- 账号已有目录时，复用调用方传入的目录 ID，不要再声明 `ALIYUN::CloudSSO::Directory`。账号尚无目录且目录生命周期需要由本栈管理时，才创建该资源。
- 创建目录时需选择目录所在地域。云SSO身份、权限和授权关系等数据保存在该地域；该地域与ECS、RDS等资源部署地域无关，也不要求为多地域云资源创建多个目录。地域选定后不能原地修改，如需更换必须先删除已有目录，再在目标地域创建。
- 支持创建目录的地域以[创建云SSO目录](https://help.aliyun.com/zh/cloudsso/user-guide/create-the-cloudsso-directory)官方清单为准；不要把本地记录的示例地域当作模板校验白名单。

## 目录资源与命名

- `ALIYUN::CloudSSO::Directory` 用于创建目录，不依赖 `ALIYUN::CloudSSO::Group` 或 `ALIYUN::CloudSSO::User`；后两者通过 `DirectoryId` 使用其输出。已核实的输出属性是 `DirectoryId`。
- `DirectoryName` 为可选 `String`：需要可预测、可审计的目录名时显式指定；省略时系统自动生成目录名。该属性允许更新。
- 指定目录名时必须全局唯一，长度2–64字符，仅可包含小写字母、数字与连字符（-）；不能以连字符开头或结尾，不能连续连字符，也不能以 `d-` 开头。
- 不要把 `GroupName`（允许英文字母、数字、`_`、`-`、`.`，最长128）或 `UserName`（另允许 `@`，最长64，目录内唯一）的规则套用到目录名。

## 目录ID来源与依赖

- **复用既有目录**：`Group` / `User` 的 `DirectoryId` 引用调用方提供的目录 ID参数，例如 `{"Ref": "<DirectoryIdParameter>"}`。目录由控制台、其他模板或SCIM等流程管理时采用该方式。
- **同栈创建目录**：先声明 `ALIYUN::CloudSSO::Directory`，依赖它的 `Group` / `User` 使用 `{"Fn::GetAtt": ["<DirectoryLogicalId>", "DirectoryId"]}` 获取目录 ID，使身份资源在目录可用后创建。需要输出目录标识时也使用该表达式。
- 在同一目录内管理多个用户或用户组时，各资源的 `DirectoryId` 应来自同一个目录 ID来源，避免混用不同目录。

## 条件创建

- 仅在确有按条件创建或跳过目录的需求时使用 `Condition`。目录资源挂条件后，经其 `DirectoryId` 输出取值的 `Group`、`User` 与相关 Outputs 应挂同一或等价成立的条件，否则条件不成立时会引用未创建资源。
- 条件不成立但仍需管理身份的分支，应改为引用调用方传入的既有目录 ID参数，并按业务要求声明互斥条件。
- 条件只决定资源与输出是否创建，不放宽字段约束：条件成立分支中的 `DirectoryName`、`GroupName`、`UserName` 仍须满足各自的必填、唯一性与格式要求。

## 容易踩的坑

- 在已有目录的企业管理账号上再次声明 `Directory`，导致与“一个目录”限制冲突；应改为传入既有目录 ID。
- 把目录地域当作后续可调整属性；实际更换地域需要删除并重建目录。
- 只给 `Directory` 挂条件，而让引用其输出的身份资源或输出无条件创建，形成悬空引用。
- 以为目录创建成功就完成了SAML、SCIM、用户组成员关系或访问授权；这些能力需要对应产品配置或资源，不能从 `Directory` 字段推断。

## 官方资料

- [ALIYUN::CloudSSO::Directory资源schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-directory)：`DirectoryName` 可选、允许更新、命名约束与 `DirectoryId` 输出。
- [创建云SSO目录](https://help.aliyun.com/zh/cloudsso/user-guide/create-the-cloudsso-directory)：目录为云SSO实例、一个企业管理账号一个目录、地域选择与存储、删除重建、目录名全局唯一。
