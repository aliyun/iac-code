# 云SSO（CloudSSO）产品入口

云SSO基于阿里云资源目录RD（Resource Directory）提供多账号统一身份管理与访问控制：在云SSO身份目录中维护企业内访问阿里云的用户与用户组，支持SAML 2.0单点登录，并统一配置用户或用户组对RD成员账号的访问权限（[什么是云SSO](https://help.aliyun.com/zh/cloudsso/product-overview/what-is-cloudsso)）。本入口适用于在阿里云 ROS 模板中选择目录、用户组与用户资源；字段级定义以官方 ROS 资源 schema 为准。

## 核心选型

- **是否选择云SSO**：需要在RD多账号范围内统一治理身份、登录与授权时选择云SSO；仅管理单个阿里云账号内的身份与权限时使用该账号的RAM。云SSO拥有独立身份目录并复用RAM权限策略语法，用户经云SSO用户门户访问RD账号。产品能力与边界见[选择云SSO身份源、登录与授权方式](knowledge://clouds/aliyun/products/cloudsso/identity-and-access-capabilities.md)。
- **`ALIYUN::CloudSSO::Directory`**：创建云SSO目录，是用户与用户组的前提；输出 `DirectoryId`。一个企业管理账号只能创建一个目录：已有目录时复用既有目录 ID，尚无目录且需要随栈管理时才创建。地域、命名与条件创建见[创建或复用云SSO目录](knowledge://clouds/aliyun/products/cloudsso/directory-planning.md)。
- **`ALIYUN::CloudSSO::Group`**：在指定目录内创建用户组，必填 `DirectoryId` 与 `GroupName`，输出 `GroupId`。它只创建组对象，不建立用户与组的成员关系；字段约束与更新边界见[管理云SSO用户与用户组](knowledge://clouds/aliyun/products/cloudsso/user-group-management.md)。
- **`ALIYUN::CloudSSO::User`**：在指定目录内创建用户，必填 `DirectoryId` 与 `UserName`，输出 `UserId`。`UserName` 在目录内唯一且创建后不支持修改；`Status` 控制登录状态。详细判断见[管理云SSO用户与用户组](knowledge://clouds/aliyun/products/cloudsso/user-group-management.md)。

## 快速判断

- `Group` 与 `User` 均必填 `DirectoryId`：目录已存在时引用调用方提供的目录 ID；目录随同栈创建时引用 `ALIYUN::CloudSSO::Directory` 的 `{"Fn::GetAtt": ["<DirectoryLogicalId>", "DirectoryId"]}` 输出。同一目录内的用户与用户组应使用同一目录 ID 来源。
- `Group` 与 `User` 的 `Properties` 互不引用，可并列声明；并列声明不会建立成员关系，也不会配置单点登录或访问授权。
- 三类资源的标识输出为 `DirectoryId`、`GroupId`、`UserId`，均按官方 schema 使用 `Fn::GetAtt` 获取；`Ref` 对这三类资源的返回值未核实，输出资源标识时不要用 `Ref` 替代。目录名、组名、用户名的格式、长度与唯一性范围互不相同，不能互相套用。
- 用户组成员绑定、SAML配置、SCIM同步与跨账号访问配置不在上述三类资源的已核实范围内；需要时先查云SSO产品文档或对应ROS资源 schema，不要凭字段名推断。

## 相关导航

- 产品能力专题：[选择云SSO身份源、登录与授权方式](knowledge://clouds/aliyun/products/cloudsso/identity-and-access-capabilities.md)
- 目录专题：[创建或复用云SSO目录](knowledge://clouds/aliyun/products/cloudsso/directory-planning.md)
- 用户与用户组专题：[管理云SSO用户与用户组](knowledge://clouds/aliyun/products/cloudsso/user-group-management.md)
- 通用ROS写法：[ROS模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)、[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)、[阿里云产品导航](knowledge://clouds/aliyun/products/index.md)

## 官方资料

- 产品能力与操作：[什么是云SSO](https://help.aliyun.com/zh/cloudsso/product-overview/what-is-cloudsso)、[创建云SSO目录](https://help.aliyun.com/zh/cloudsso/user-guide/create-the-cloudsso-directory)、[云SSO文档中心](https://help.aliyun.com/zh/cloudsso/)。
- ROS资源schema：[ALIYUN::CloudSSO::Directory](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-directory)、[ALIYUN::CloudSSO::Group](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-group)、[ALIYUN::CloudSSO::User](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-user)。
