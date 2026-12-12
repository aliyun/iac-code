# 安装数据库扩展（Extensions）

返回 [PolarDB 主入口](knowledge://clouds/aliyun/products/polardb/polardb.md)。本页覆盖 `ALIYUN::POLARDB::Extensions` 的适用条件、依赖排序与输出引用；集群新建或复用的选择见[集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)，建库、建账号与授权见[建库、建账号与授权](knowledge://clouds/aliyun/products/polardb/database-account-privileges.md)。

## 何时采用

该资源用于在 PolarDB 集群的数据库上安装插件（扩展），不创建集群、账号或数据库。[官方 Extensions 资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-extensions)给出三个场景：在已有集群上为单个数据库安装扩展；在已有集群上为多个数据库批量安装多个扩展；新建 PolarDB PostgreSQL 集群、账号与数据库后再安装扩展。

- 典型场景是复用已有 PostgreSQL 集群：账号与目标数据库已就绪，只为单个或多个库安装一个或多个扩展。此时只声明本资源，不重复声明 `DBCluster`/`Account`/`Database`，集群 ID、账号名与库名列表经参数传入。
- 只有明确要求安装扩展时才声明本资源；集群、账号或数据库缺失时，先按上面两个专题补齐或复用既有资源，再声明本资源。
- 账号须具备目标数据库的扩展安装权限；普通账号与高权限账号的权限模型不同，授权写法见[建库、建账号与授权](knowledge://clouds/aliyun/products/polardb/database-account-privileges.md)，权限是否满足、扩展是否安装成功由部署方在云端核对。
- 引擎与版本的支持范围、可安装的扩展取值不在本页写死：`postgis` 是常见示例，不是完整枚举，完整定义与可用性以官方资源页和云端核对为准。

## 必填绑定与不可更新约束

按官方资源页的属性表核对：

- 必填且不可更新：`DBClusterId`（String，集群 ID）、`AccountName`（String，与数据库关联的账号名）、`DBNames`（List，数据库名称列表）。三者把安装动作绑定到特定集群、账号与数据库集合。
- `DBNames` 是列表：单个元素即单库安装，多个元素即多库批量安装；`Extensions`（List，可选）是要安装的扩展列表，可一次指定多个。
- 可选且官方同样标注不可更新：`Extensions`、`ResourceGroupId`（String，资源组 ID）、`SourceDBName`（String，源数据库名称）、`VpcId`（String，访问端点的 VPC ID）。按需填写，不主动补默认值；`SourceDBName`、`VpcId` 的具体语义与适用条件官方摘要未展开，使用前查官方资源页，不凭字段名推断。
- **全部属性均不可更新**：更换绑定的集群、账号或数据库（含库名列表变化）只能替换资源重建，不能原地更新。设计时先确定集群、账号与目标库清单；为新增库追加安装前，先评估替换带来的影响，而不是当作可更新配置直接改。

## 依赖与排序

前提：集群已存在、账号已存在且有扩展安装权限、目标数据库已创建。是否需要显式排序，取决于**账号与数据库是否在本栈声明**，而不是集群是新建还是复用；规则与[建库、建账号与授权](knowledge://clouds/aliyun/products/polardb/database-account-privileges.md)、[集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)一致：

- **复用集群，账号与库也已在云端就绪**（最常见）：集群 ID 经 String 参数传入 `DBClusterId`，不要对参数写 `Fn::GetAtt`；账号名与库名填创建它们时使用的同一名称或用户给定值，就绪状态由调用方保证。本栈没有前置资源，不需要 `DependsOn`。
- **复用集群，但账号或库在本栈新建**：集群 ID 仍经参数传入，账号名与库名引用创建 `Account`/`Database` 时使用的同一参数或用户给定名称。名称字符串经参数传递不形成隐式依赖，必须用 `DependsOn` 把本资源排在同栈账号与数据库之后；复用集群不等于可以省略排序。
- **同栈新建集群**（官方场景 3）：`DBClusterId` 用 `Fn::GetAtt` 引用同栈 `DBCluster` 的返回属性，由属性引用形成隐式依赖，但该依赖只覆盖集群；`Account`、`Database` 没有 `Fn::GetAtt` 返回属性，账号名与库名仍是名称字符串，经参数传递不形成隐式依赖，须另用 `DependsOn` 把本资源显式排在账号与数据库之后，否则安装可能先于建账号、建库执行而失败。

最短片段（占位符，逻辑 ID 以用户指定为准）：

```yaml
<扩展安装逻辑ID>:
  Type: ALIYUN::POLARDB::Extensions
  DependsOn:            # 仅同栈创建账号/库时需要
    - <账号逻辑ID>
    - <数据库逻辑ID>
```

## 输出引用

官方返回值为“无”：本资源**没有 `Fn::GetAtt` 返回属性**，不要为它臆造输出。需要输出集群 ID、账号名、库名列表或扩展列表时，用 `Ref` 引用对应的输入参数，或引用同栈资源的合法返回属性（如集群的 `DBClusterId`）；用户明确要求 `Ref` 本资源时按其约束书写，不因此推断出不存在的返回属性。

## 易错边界

- 把安装绑定当作可更新配置：改 `DBClusterId`、`AccountName` 或 `DBNames` 触发资源替换而非原地变更。
- 同栈缺显式排序：名称字符串不产生隐式依赖，只引用集群属性也不会等待建账号、建库完成；复用集群但同栈新建账号或库时同样要写 `DependsOn`。
- `DBNames`、`Extensions` 是 List，经 Json 参数传入时保持列表结构，不要压成单个字符串；`DBClusterId`、`AccountName` 是单值 String，两类不要混写。
- 字段缺口按主入口的核对顺序查官方资源页或 `GetResourceType` 元数据，不凭字段名或 API/SDK 参数推断 ROS 属性与取值。
