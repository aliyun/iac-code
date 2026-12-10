# 管理 E-HPC 集群用户

返回 [弹性高性能计算 E-HPC 产品入口](knowledge://clouds/aliyun/products/ehpc/ehpc.md)。本专题说明 `ALIYUN::EHPC::Users` 的采用时机、集群依赖、用户列表结构、更新与输出边界；完整约束与更新行为以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ehpc-users)为准。

## 何时采用

集群已经创建或已有真实集群 ID，需要为该集群批量添加普通用户或具备 sudo 权限的管理员用户时，采用本资源。它只向 `ClusterId` 指定的集群添加用户，不创建集群、不修改节点数量、不替代调度器或域账号选择，也不管理 RAM 账号、SSH 密钥或控制台登录权限；首次创建集群仍应使用[创建 E-HPC 集群](knowledge://clouds/aliyun/products/ehpc/create-cluster.md)。若需求是查询节点，改用[查询 E-HPC 集群节点](knowledge://clouds/aliyun/products/ehpc/query-nodes.md)。

## 集群依赖与传入方式

- **同栈创建后添加用户**：先声明 `ALIYUN::EHPC::Cluster`，`ClusterId` 使用 `{"Fn::GetAtt": ["<集群逻辑ID>", "ClusterId"]}`，通过集群输出建立隐式依赖，ROS 先完成集群创建再添加用户，无需额外 `DependsOn`。
- **复用已有集群**：不声明集群资源，调用方通过 `String` 参数传入真实集群 ID，用户资源直接 `Ref` 该参数；集群 ID 应来自集群创建结果或集群查询入口，不要写猜测值。
- **集群 ID 不可在线更换**：官方属性表标注 `ClusterId` 不允许更新，规划栈更新时不要把它当作可修改字段，需要更换目标集群时应按新资源处理。`ClusterId` 是独立的 string 属性，不要把集群 ID 拼进用户列表。

## 用户列表与权限

`Users` 为必填 list，不是字符串或单个用户对象。官方资源文档正文写“添加的用户数量小于100”，示例参数元数据使用 `MaxLength: 100`；完整数量校验以目标 schema 为准，不要把正文表述放宽成更大的自定上限。列表项字段（`Properties.Users[]`）均为必填：

- `Name`：用户名，6–30 个字符，必须以英文字母开头，可包含字母、数字和句点（.）；不允许更新。字段名是 `Name`，不是 `UserName`，不要按 API/SDK 参数名推断 ROS 字段名。
- `Password`：密码，8–30 个字符，须包含大写英文字母、小写英文字母、数字、特殊字符 `~!@#$%^&*-_+=|{}[]:;'/<>,.?/` 四类中的至少三类；允许更新。
- `Group`：用户组，取值 `users`（普通权限组，适用于只需提交、调试作业的普通用户）或 `wheel`（sudo 权限组，适用于需要安装软件、重启节点等管理集群的管理员）；允许更新。

```json
"Properties": {
  "ClusterId": {"Fn::GetAtt": ["<集群逻辑ID>", "ClusterId"]},
  "Users": {"Ref": "<用户列表Json参数>"}
}
```

该片段只演示属性层级与依赖方式；复用已有集群时，`ClusterId` 改为 `Ref` 引用 `String` 参数。

## 输入与脱敏

- `Users` 可在 `Properties` 中直接写列表，也可经 `Json` 类型参数整体传入；经参数传入时实际取值必须是合法 JSON 数组并满足上述数量与列表项约束，不要拼接字符串。
- 用户信息含密码时，对相应 `Json` 参数在 `Parameters` 下的参数定义内设置 `NoEcho: true`，避免敏感值在控制台或查询结果中回显；`NoEcho` 是参数属性，不是资源属性。
- 官方示例为 `Users` 的 `Json` 参数配置了 `AssociationProperty: List[Parameter]` 与相应 `AssociationPropertyMetadata`，用于控制台表单渲染，属可选元数据；仅在明确要求对应字段和值时写入，不影响服务端用户列表约束。

## 更新与输出边界

- 更新行为：`Users` 与列表项 `Group`、`Password` 允许更新；`ClusterId` 与列表项 `Name` 不允许更新。更换目标集群或修改用户名应按新资源或新用户处理，不能当作原地更新，必要时按官方文档的替换或删除流程处理。
- 输出属性：官方文档“返回值”一节为 `Fn::GetAtt` 标明“无”，该资源没有可经 `Fn::GetAtt` 获取的输出属性；不要套用 `ALIYUN::EHPC::Cluster` 的 `ClusterId`、`Name` 等输出，也不要臆造属性名。`Ref` 指向该已声明资源是合法引用，可直接作为输出值表达式；其返回值的具体语义未在离线资料中覆盖，需要时查询目标 schema。
- 权限效果由 `Group` 与集群域账号体系共同决定；本资源只写入集群用户。

## 易错边界

- `Users` 是列表：写成字符串、拼接文本或把列表项移动到其他层级都不符合属性类型；`Name`、`Password`、`Group` 位于列表项内，不是资源顶层字段。
- `ClusterId` 指向不存在的集群时无法完成添加；先确认真实集群 ID 再引用。
- 密码类别和长度不满足约束时，即使 JSON 语法正确也无法通过产品校验。
- 该资源没有 `Fn::GetAtt` 输出；引用输出前先确认当前 schema，避免使用旧文档或臆造字段。

## 官方资料

- [`ALIYUN::EHPC::Users` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ehpc-users)
- [`ALIYUN::EHPC::Cluster` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ehpc-cluster#concept-2427604)
