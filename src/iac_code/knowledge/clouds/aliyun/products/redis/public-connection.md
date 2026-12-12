# 申请公网连接地址

相关选型：[Redis 选型指南](knowledge://clouds/aliyun/products/redis/redis.md)。

## 何时采用

`ALIYUN::REDIS::Connection` 用于为**已有实例**申请公网连接地址，不创建实例；创建 Redis/Tair 实例不会自动附带公网地址，需要公网入口时必须显式申请，可用本资源纳入栈管理。适用于外部联调、数据迁移等明确需要公网访问的场景。[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-redis-connection)

与主指南「生产环境仅内网访问、禁止公网直连」的结论衔接：仅在确有需要时申请，并把安全 IP 白名单收紧到确需访问的来源网段；临时场景结束后回收公网地址，恢复仅内网访问。

## 资源依赖与复用选择

- 依赖一个已存在的实例：`InstanceId` 必填，指向目标实例。与实例同栈创建时用 `Ref` 引用实例资源，ROS 据此先创建实例、再为其申请地址；复用已有实例时由参数传入实例 ID，须确认实例已存在，否则地址申请会失败。
- 申请到公网地址不等于放开访问：可达性仍受实例安全 IP 白名单控制，须放通联调或迁移来源网段才能连通，白名单与传输加密建议见主指南「网络配置」。
- 复用与接管：Connection 只能新申请地址，不能接管实例已有的公网地址。实例已存在同连接类型的公网地址（无论此前经控制台、API 还是其他资源栈申请）时，再次创建会因 `NetTypeExists`（指定的网络类型已经存在）失败；纳入栈管理前须先释放旧地址，或继续在栈外复用旧地址。[AllocateInstancePublicConnection](https://www.alibabacloud.com/help/zh/redis/developer-reference/api-r-kvstore-2015-01-01-allocateinstancepublicconnection-redis)

## 创建前必须确定的配置（不允许更新）

以下必填项、取值范围与更新约束依据[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-redis-connection)：

- `InstanceId`、`ConnectionType`、`ConnectionStringPrefix`：必填，**不允许更新**。创建后不能通过普通更新栈更换关联实例、切换连接类型或修改地址前缀，变更路径见下文「变更决策与易错边界」。
- `ConnectionStringPrefix`：以小写字母开头，仅由小写字母与数字组成，长度 8~40 个字符。生成的公网连接地址格式为 `<前缀>.redis.rds.aliyuncs.com`；前缀确定后不可改，命名时预留业务与环境标识。
- 前缀校验口径存在来源差异：官方 ROS 文档为 8~40 位小写字母与数字；GetResourceType 属性摘要描述长度为 8~64，校验模式为 `^[a-z][a-z0-9-]{7,63}`（允许连字符，摘录不完整）。按官方文档的 8~40 位纯小写字母数字取值可同时满足两者，不据摘要放宽为含连字符或更长前缀；确需其他口径时，先经上述官方资源文档或 ROS `GetResourceType` 查询 `ALIYUN::REDIS::Connection` 的当前 schema 确认，不直接采用摘要口径。
- `ConnectionType`：申请公网地址取 `Public`；官方取值列表另含 `Direct`，GetResourceType 属性摘要提到它是集群实例的直连地址，但描述被截断，完整语义与适用条件以官方资源定义为准，不要凭猜测选用。

## 可调整项与输出

- `Port`：必填，**允许更新**，取值 1024~65535；服务端口可在创建后通过更新栈原地调整，客户端需按新端口重连。连接地址域名由不可更新的前缀决定，更新 `Port` 只调整端口、不改域名，无需替换资源；因此栈输出与下游通过 `Fn::GetAtt` 读取 `ConnectionString` 的引用无需改动，只需更新客户端连接端口。
- 用 `Fn::GetAtt` 读取 `ConnectionString`，获得完整连接地址，供栈输出或下游资源引用。
- 参数化时 `InstanceId`、`ConnectionType`、`ConnectionStringPrefix` 用 `String` 参数，`Port` 用 `Number` 参数；其余属性细节与示例见上述官方资源文档。

## 变更决策与易错边界

决策规则：只调整 `Port`→原地更新，连接地址域名不变；改前缀、换关联实例或改连接类型→普通更新栈无法原地完成，按「申请新地址」规划，两种路径任选。

- 更换地址前缀、更换关联实例或改变连接类型都不允许更新，普通更新栈无法原地修改这些属性。ROS 默认不允许替换更新（`UpdateStack` 的 `ReplacementOption` 默认 `Disabled`），修改这些属性的更新栈会失败。官方文档同时说明修改更新的优先级高于替换更新：即使开启替换更新，仅变更 `Port` 等允许更新的属性仍按原地修改生效，不会触发删除重建。[UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack)
- 「申请新地址」两种路径任选：
  - 新建一个 Connection 资源，客户端切换到新连接串后再回收旧地址；适合更换关联实例（新旧实例的地址可并存，便于灰度切换与回退）。同实例改前缀时受上文 `NetTypeExists` 限制，新旧地址不能并存灰度，须先释放旧地址再申请新地址。
  - 显式启用替换更新（控制台更新资源栈时开启，或置 `ReplacementOption=Enabled`），由 ROS 删除旧资源后重建，资源物理 ID 变化，公网地址随之释放并重新申请，期间连接中断。[替换更新](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)
- 两种做法客户端都需更新连接串，应提前通知并安排切换窗口。
- 常见错误：误以为创建实例即自带公网地址；计划「更新栈改前缀」或「把同一个 Connection 指向新实例」并期望原地生效；以为修改不允许更新的属性会自动触发替换——替换更新须显式启用，默认不会发生。

## 生效条件与回收

- 公网地址在资源创建成功后才生成；连接前用 `Fn::GetAtt` 读取 `ConnectionString` 的完整地址，并确认白名单已放行客户端来源地址。
- 排查公网连不通时先核对白名单，再核对地址与端口。
- 联调或迁移结束后，从栈中移除该 Connection 资源以回收公网地址，恢复仅内网访问的安全形态。
