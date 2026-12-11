# 规划目录与身份来源及条件部署

为 `ALIYUN::CloudSSO::Group` / `ALIYUN::CloudSSO::User` 规划目录来源与身份接入方式，或需要按环境开关条件创建/跳过这些资源时读本页。

## 何时采用

- 企业在阿里云上有多个成员账号，需要一处维护人员身份、再向各账号分发访问权限：云SSO 基于资源目录 RD 实现多账号统一身份管理与访问控制，支持用户目录、SAML 单点登录及跨账号权限配置（[什么是云SSO](https://help.aliyun.com/zh/cloudsso/product-overview/what-is-cloudsso)）。
- 企业已有身份管理系统，希望一次配置与阿里云的单点登录：优先一次性配置 SAML 单点登录接入，而不是把企业用户逐个搬进云SSO 目录；需要在模板中逐个管理的少量身份对象用 `ALIYUN::CloudSSO::User` 自建。SAML 与跨账号权限配置的具体流程见[云SSO 产品文档](https://help.aliyun.com/zh/cloudsso/)。

## 复用已有目录还是同栈创建

- 复用已有目录（已核实的路径）：两类资源仅引用 `DirectoryId`（string，必填），不创建目录。目录 ID 由调用方提供，通常经 String 参数用 `Ref` 传入；同一目录内管理用户组与用户时，两者 `Ref` 同一个参数，避免落到不同目录。不要为了「让模板自洽」而在同一栈里臆造目录创建资源。
- 同栈创建目录或建立成员关系（未核实，先查 schema）：目录创建资源、用户组成员绑定资源、访问配置与 SAML 设置的 ROS 支持情况不在已核实材料覆盖范围内。需要时查[云SSO 产品文档](https://help.aliyun.com/zh/cloudsso/)与 ROS `GetResourceType` 元数据或官方资源文档，再决定放在模板内还是模板外；不得凭字段名或 API/SDK 参数推断资源类型或层级；仍无法确认时按「目录已存在」设计并在交付说明中写明前提。
- `DirectoryId` 是云SSO 目录标识，不是成员账号 UID，也不是资源目录 ID；填错层级会让身份对象落到错误目录或直接校验失败（[Group 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-group)、[User 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-user)：`DirectoryId` 为必填的已有目录 ID）。
- 名称唯一性的作用域是「目录内」：跨目录的同名用户或同邮箱不构成冲突，多目录场景要按目录分别核对，而不是全局去重。
- 身份对象输出的 `GroupId` / `UserId` 标识可作为后续栈或人工权限配置的输入，取法分别见[创建与复用云SSO 用户组](knowledge://clouds/aliyun/products/cloudsso/group-management.md)与[开通与维护云SSO 用户](knowledge://clouds/aliyun/products/cloudsso/user-management.md)。

## 按条件创建与跳过

需要按环境或开关决定是否创建用户/用户组时：

- 在 `Conditions` 中定义条件（如用 `Fn::Equals` 比较环境参数取值），资源挂对应 `Condition`。
- 依赖该资源的输出必须挂相同 `Condition`；否则条件不成立时输出会引用未创建的资源，导致模板失败。跳过分支下不要保留对未创建资源的 `Fn::GetAtt`。
- 资源与输出上的 `Condition` 名必须与 `Conditions` 中的定义逐字一致；多环境共用模板时按环境分别定义条件，避免跳过分支误建资源。

最短局部片段（占位符，非完整模板）。`Resources` 内：

```json
"<UserLogicalId>": {
  "Type": "ALIYUN::CloudSSO::User",
  "Condition": "<ConditionName>",
  "Properties": {
    "DirectoryId": {"Ref": "<DirectoryIdParameter>"},
    "UserName": {"Ref": "<UserNameParameter>"}
  }
}
```

配套输出在 `Outputs` 内，挂同一条件：

```json
"<UserOutput>": {
  "Condition": "<ConditionName>",
  "Value": {"Fn::GetAtt": ["<UserLogicalId>", "UserId"]}
}
```

条件函数与更多条件部署模式见共享 Wiki [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 易错边界

- 把「声明了组和用户」当成「权限已经配好」：身份对象创建成功不等于成员关系或访问权限生效，排查权限问题时先确认成员绑定与权限分发这一层是否存在。
- 目录 ID 硬编码、跨环境复用或传错：目录是环境边界，换环境不换 `DirectoryId` 会把身份对象写进另一个目录；身份对象创建失败或落错目录时，先核对 `DirectoryId` 的来源参数与实际目录，而不是调整命名属性。
- 条件输出漏挂 `Condition` 是条件部署常见的失败点，交付前逐项核对资源与输出的条件挂载。
