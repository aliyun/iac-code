# 选择云SSO身份源、登录与授权方式

返回[云SSO产品入口](knowledge://clouds/aliyun/products/cloudsso/cloudsso.md)。本专题整理影响云SSO采用与ROS资源选择的产品能力：身份来源、登录方式与访问授权；这些能力不等于 `ALIYUN::CloudSSO::Directory`、`ALIYUN::CloudSSO::Group`、`ALIYUN::CloudSSO::User` 的字段配置。

## 何时选择云SSO

- 云SSO面向基于RD的多账号统一身份治理；RAM面向单个阿里云账号内的身份与权限管理。需要为RD多个成员账号集中维护用户、用户组、登录和授权时选择云SSO；只治理单账号资源时优先考虑该账号的RAM。
- 云SSO与RAM是两套独立身份体系，但云SSO复用RAM权限策略语法。云SSO用户经云SSO用户门户访问RD账号；官方架构中，用户可通过RAM角色或RAM用户访问RD账号云资源：经RAM角色访问本质上是云SSO用户再次单点登录并扮演目标账号中的RAM角色，适用于支持RAM角色的云服务；经RAM用户访问依赖RAM用户同步，适用于不支持RAM角色的云服务（[什么是云SSO](https://help.aliyun.com/zh/cloudsso/product-overview/what-is-cloudsso)）。
- 上述差异决定的是产品与账号治理范围，不改变ROS资源的必填字段或命名约束。

## 身份来源

- 云SSO身份目录中的用户与用户组可由管理员手动维护，也可通过SCIM协议从企业身份管理系统同步到云SSO身份目录。
- 使用ROS模板维护用户或用户组前，先确认身份生命周期由哪个来源负责：企业身份系统已作为权威身份源并启用SCIM时，避免再用模板创建同名用户或同邮箱用户；以基础设施即代码作为唯一来源时，再采用本产品目录下的用户与用户组资源。
- SCIM同步配置本身不在已核实的三类ROS资源范围内；需要时查询云SSO产品文档或对应资源 schema。

## 登录方式

- 云SSO目录用户可使用用户名、密码和多因素认证（MFA）访问阿里云，也可与企业身份管理系统配置SAML 2.0单点登录。
- 登录方式影响用户如何进入云SSO用户门户，不改变 `ALIYUN::CloudSSO::User` 的 `UserName`、`Email`、`Status` 等字段约束。
- SAML单点登录配置不在已核实的三类ROS资源范围内，不要从 `User` 或 `Directory` 字段推断配置层级。

## 访问授权

- 云SSO可统一配置用户或用户组对RD内成员账号的访问权限；管理员可按RD组织结构选择账号、分配可访问身份和具体权限，并随时修改或删除授权。
- `ALIYUN::CloudSSO::Group` 与 `ALIYUN::CloudSSO::User` 只创建身份对象，不建立用户组成员绑定，也不完成访问配置或多账号授权。
- 需要成员关系、访问配置或跨账号授权时，先查询云SSO操作文档和对应ROS资源 schema；未核实前不要把API或SDK参数直接映射为ROS属性。

## 相关页面

- 目录创建与复用：[创建或复用云SSO目录](knowledge://clouds/aliyun/products/cloudsso/directory-planning.md)
- 用户与用户组资源约束：[管理云SSO用户与用户组](knowledge://clouds/aliyun/products/cloudsso/user-group-management.md)

## 官方资料

- [什么是云SSO](https://help.aliyun.com/zh/cloudsso/product-overview/what-is-cloudsso)：产品定位、身份目录、SCIM、SAML与RD授权能力。
- [云SSO文档中心](https://help.aliyun.com/zh/cloudsso/)：身份源、单点登录、访问配置与成员关系的产品操作入口。
