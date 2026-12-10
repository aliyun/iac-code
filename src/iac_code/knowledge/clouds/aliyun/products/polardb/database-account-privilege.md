# 建库、账号与授权

何时采用：在集群内创建数据库、创建数据库账号、管理账号对库的授权时阅读本页。三者都依赖集群（`DBClusterId`）；账号与库必须先存在，授权才有效。集群的创建与复用见[管理集群、节点与访问白名单](knowledge://clouds/aliyun/products/polardb/cluster-and-network.md)。


## ALIYUN::POLARDB::Database（数据库）

在集群内创建数据库。必填属性：`DBClusterId`、`DBName`、`CharacterSetName`；字符集取值需与引擎版本匹配，按官方 Schema 核对。

可选地在建库的同时授权：指定 `AccountName` 与 `AccountPrivilege`（权限区分 `ReadOnly`、`ReadWrite` 等，完整枚举见官方 Schema），为已有或同栈的**普通账号**授权。当建库授权与 `Account` 资源使用同一用户名参数时，二者没有直接属性引用，应给 `Database` 加 `DependsOn` 指向账号资源，使授权等待账号创建完成：

```yaml
<用户指定的数据库逻辑ID>:
  Type: ALIYUN::POLARDB::Database
  DependsOn: <用户指定的账号逻辑ID>
  Properties:
    DBClusterId: {Ref: <集群ID参数名>}   # 同栈集群改用 Fn::GetAtt 取 DBClusterId
    # 其余属性按需求与官方 Schema 填写
```

`Database` 没有可用于 `Fn::GetAtt` 的返回属性；需要输出库名时引用对应输入参数或用户给定值，不要对该资源写 `Fn::GetAtt`。

## ALIYUN::POLARDB::Account（账号）

由 `DBClusterId`、`AccountName`、`AccountPassword` 在集群内创建数据库账号。`AccountType` 按权限要求选择：普通账号用 `Normal`；该属性默认值为 `Super`（高权限账号），因此需要普通账号或库级最小权限授权时必须显式写 `AccountType: Normal`，不能依赖默认值。账号命名等约束以官方 Schema 为准。口令通过 `NoEcho: true` 参数传入并遮蔽，避免在任何输出中回显。该资源没有可用于 `Fn::GetAtt` 的返回属性；需要输出账号名时引用对应输入参数。

## ALIYUN::POLARDB::AccountPrivilege（独立授权）

以独立资源把某账号对某数据库的权限单独声明和管理。四个属性均为 String、必填且不可更新：`DBClusterId`（所属集群）、`AccountName`（账号名）、`DBName`（目标数据库名）、`AccountPrivilege`（权限，允许值 `ReadWrite`、`ReadOnly`、`DMLOnly`、`DDLOnly`）。`DBName` 可用英文逗号分隔多个库名一次授权多库；此时 `AccountPrivilege` 中的权限个数必须与库名个数一致，并按顺序一一对应。

引用关系：`DBClusterId` 对同栈集群用 `Fn::GetAtt` 取 `DBCluster` 的 `DBClusterId`，已有集群由集群 ID 参数传入；`AccountName`、`DBName` 是名称字符串，而 `Account`、`Database` 没有返回属性，因此填写创建它们时使用的同一参数或用户给定名称，不能对这两个资源写 `Fn::GetAtt`。

账号与库必须先存在；账号名/库名经参数传递时不会形成对同栈 `Account`/`Database` 资源的隐式依赖，须用 `DependsOn` 显式排序。它与 `Database` 内嵌的 `AccountName`/`AccountPrivilege` 授权是两种可选写法，同一账号—数据库组合的授权只在一处表达，避免重复或相互覆盖。官方文档未列出该资源可引用的 `Fn::GetAtt` 返回属性；需要输出账号名或库名时引用对应输入参数，不要臆造返回属性。

## 官方来源

- Database：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-database>
- Account：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-account>
- AccountPrivilege：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-accountprivilege>
