# 添加 E-HPC 集群用户

[返回 E-HPC ROS 入口](knowledge://clouds/aliyun/products/ehpc/ehpc.md)

`ALIYUN::EHPC::Users` 用于向指定集群批量添加用户，不创建集群或节点。目标集群可以已有，也可以由同栈 `ALIYUN::EHPC::Cluster` 创建；两种 `ClusterId` 输入方式及隐式依赖见主入口。字段定义见 [`ALIYUN::EHPC::Users` 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ehpc-users)。

## 组织用户列表与权限

`Properties.ClusterId` 与 `Properties.Users` 均必填。`Users` 是用户对象列表，不是字符串；官方属性表要求每批添加人数小于 100，因此 ROS 编排按 1–99 项准备输入。其他资料或其他用户 API 出现的上限 100 不能替代这一属性表约束，也不应把 1–99 推广为所有接口的通用上限；遇到 schema 差异时核对目标环境定义。

每个列表项都必须包含：

- `Name`：6–30 个字符，必须以英文字母开头，可包含字母、数字和句点（.）。ROS 字段名是 `Name`，不是 `UserName`。
- `Password`：8–30 个字符，至少包含大写英文字母、小写英文字母、数字、特殊字符中的三类。完整特殊字符集合以当前官方资源页为准，不把局部字符摘录当成校验白名单。
- `Group`：`users` 表示普通权限组，适合提交、调试作业；`wheel` 表示 sudo 权限组，可安装软件、重启节点等，只分配给确有管理需求的用户。

## 传递敏感输入

`Users` 可直接写列表，也可通过 `Json` 类型参数整体 `Ref` 传入；实际值必须是 JSON 数组，不是序列化后的 JSON 文本字符串或单个用户对象。含密码的列表通过参数传入时，应按 [ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)在该参数定义中设置 `NoEcho: true`，遮盖资源栈创建和查看时的参数值。脱敏不改变列表类型，也不替代密码复杂度及凭据存储、传输保护。

`AssociationProperty: List[Parameter]` 与 `AssociationPropertyMetadata` 是控制台表单的可选展示元数据，不是添加用户的产品前提，不改变列表结构或权限约束；只按实际任务要求填写。

## 更新、输出与排查边界

`ClusterId` 和列表项 `Name` 不允许更新，`Users` 以及列表项 `Group`、`Password` 允许更新。不要把列表整体可更新理解为用户名可原地改名，也不要把更换目标集群当作普通字段更新；变更前应按当前资源定义评估替换或重建影响。

官方“返回值”一节明确列出 `Fn::GetAtt` 为无，因此不能为该资源臆造 `ClusterId`、用户列表等输出，也不能套用 `ALIYUN::EHPC::Cluster` 的输出。当前资料没有说明该资源的 `Ref` 返回值语义；需要依赖该值时应先查目标 schema，不要假定它等于集群 ID。

排查时先区分集群依赖、输入形状和账号约束：集群尚未创建或 ID 错误属于 `ClusterId` 问题；把数组传成字符串属于参数类型问题；使用 `UserName`、缺少 `Group`、用户名或密码不合规则属于列表项问题。`DATASOURCE::EHPC::Nodes` 不能替代本资源添加用户。
