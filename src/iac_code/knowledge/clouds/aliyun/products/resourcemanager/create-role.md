# 创建资源管理角色

## 何时采用

栈内需要新建一个可被受信主体扮演的角色，并随栈管理其生命周期时，使用 `ALIYUN::ResourceManager::Role`。谁能扮演角色由 `AssumeRolePolicyDocument` 决定；角色名与扮演策略由调用方提供。只是引用已有角色时，由调用方传入其标识即可，无需声明本资源。

本类型只管理角色本身，属性中不含资源组字段，创建角色不依赖资源组；查询资源组见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)。为角色附加权限策略等其他能力未在官方摘录中确认，需要时查官方资源定义。

## 依赖与配置判断

属性位于 `Resources.<逻辑ID>.Properties` 下，为顶层字段，无嵌套配置对象。已核实常用属性：

- `RoleName`（string，必填）：角色名称。
- `AssumeRolePolicyDocument`（map，必填）：扮演角色的权限策略内容，JSON 对象。可经 `{"Ref": "<Json 参数名>"}` 引用 `Json` 类型参数传入。策略内部结构属于策略文档本身，不是 ROS 属性嵌套；语法以官方策略文档与资源定义为准，策略应只允许预期主体扮演角色。
- `Description`（string，可选）：角色描述，按需写入。
- `MaxSessionDuration`（integer，可选）：角色最大会话时间，取值 3600–43200 秒，默认 3600。需要更长会话时显式设置并核对范围；调用方明确指定时，即使等于默认值也写入。

敏感内容处理：扮演策略等敏感参数可按需在参数定义中设置 `NoEcho: true` 避免回显；敏感参数与策略全文不应作为栈输出。

依据：[ALIYUN::ResourceManager::Role 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role)。其他部署模式的条件必选项、完整属性集与版本差异以该定义为准。

## 可用输出

`Fn::GetAtt` 第二元素的合法取值：`Arn`、`AssumeRolePolicyDocument`、`CreateTime`、`Description`、`MaxSessionDuration`、`RoleId`、`RoleName`、`UpdateDate`。常用 `RoleId` 与 `Arn`，局部写法如 `{"Fn::GetAtt": ["<角色逻辑ID>", "RoleId"]}`。

官方摘录未给出 `Ref` 对该角色的返回值；需要角色标识时优先使用上述输出，必要时查官方定义，不要假定 `Ref` 语义。

## 易错边界

- `MaxSessionDuration` 超出 3600–43200 不符合资源定义；经参数传值时按该范围核对。
- 不要把策略内部字段拆成 ROS 资源属性；策略结构问题查官方策略文档，不是资源 schema。
- 输出属性以官方列表为准，不得凭 RAM API/SDK 字段名臆造未列出的属性。
- 按条件启用角色时，引用其属性的输出须带相同条件，见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)。
