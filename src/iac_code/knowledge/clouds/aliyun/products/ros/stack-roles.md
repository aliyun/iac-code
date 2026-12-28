# ROS 资源栈角色与模板来源

外部平台用调用身份（AK 或临时凭证）请求 ROS，按需授予建栈、查询等操作权限。指定[资源栈角色](https://help.aliyun.com/zh/ros/user-guide/use-the-resource-stack-role)时，由 ROS 扮演该角色操作云资源，角色信任 ROS 并按模板所需授权。未指定时检查调用方的资源权限，无需照搬原平台的全部权限。

[CreateStack 授权表](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createstack)列出必需的 Stack 和按模板 ID 授权的 Template 资源，未列服务专有条件键。`RamRoleName` 和 `TemplateURL` 是请求参数，不能据此构造 RAM 条件键来限制角色名或 OSS 路径。

由可信平台固定允许的角色和模板来源，限制谁能绕过平台直接调用。只用模板库时校验 `TemplateId` 白名单并拒绝其他模板输入。使用 OSS 时校验桶与对象路径，另用 OSS 权限控制对象读写。
