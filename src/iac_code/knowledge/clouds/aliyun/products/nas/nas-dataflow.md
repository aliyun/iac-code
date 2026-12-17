# NAS 数据流动（DataFlow）

本页是 [文件存储 NAS 主参考](knowledge://clouds/aliyun/products/nas/nas.md) 的专题，覆盖 `ALIYUN::NAS::DataFlow` 的用途、前置条件、字段约束与局部示例。适用于在既有文件系统上配置与同地域 OSS 之间的数据流动，需要自动导入时，配置导入策略和有效的刷新目录。

## 何时采用

- 已有文件系统（官方示例为 CPFS）与文件集，需要在文件系统与同地域 OSS 存储桶之间建立数据流动通道，而不是新建整套 NAS 链路。
- 只补数据流动这一环：文件系统、文件集、挂载点与权限组均复用既有对象。复用栈外对象时，文件系统 ID、文件集 ID、源存储路径与吞吐由调用方经无默认值参数传入；同栈创建时改引用 `ALIYUN::NAS::FileSystem` 的 `FileSystemId` 与 `ALIYUN::NAS::Fileset` 的 `FsetId`，文件集写法见 [NAS 文件集](knowledge://clouds/aliyun/products/nas/nas-fileset.md)。
- 数据流动不承担客户端网络接入或访问授权；客户端挂载与放行仍由 [NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md) 和 [NAS 访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md) 承担。

依赖关系：`DataFlow` 通过 `FileSystemId` 依附既有文件系统，通过 `FsetId` 关联该文件系统下的既有文件集，通过 `SourceStorage` 指向源端存储；本资源不创建文件系统、文件集或 OSS 桶，创建前这些对象必须已存在，同栈创建时由资源引用保证先后顺序。

## 前置条件与选型约束

以下属性均位于 `ALIYUN::NAS::DataFlow` 的 `Properties` 下：

- `FileSystemId`：必填 String，目标文件系统 ID；CPFS 文件系统 ID 以 `cpfs-` 开头，官方示例形如 `cpfs-125487****`。其他文件系统类型的 ID 前缀与适用范围以官方资源定义为准，不要把 CPFS 示例推广为产品全局结论。
- `FsetId`：必填 String，文件集 ID；官方说明强调 CPFS 文件系统必须提供。指向既有文件集，可取 `ALIYUN::NAS::Fileset` 的输出 `FsetId`。
- `SourceStorage`：必填 String，源端仅支持同地域已存在的 OSS Bucket，属性总长度不超过 128。通常填写 `oss://<Bucket 名称>`，路径部分填写桶名。ROS `GetResourceType` 还列出 `oss://<源账号 UID>:<Bucket 名称>`，仅 CPFS for LINGJUN V2.6.0 及以上支持此账号段，跨账号访问时须填写源账号 UID。
- `Throughput`：必填 Integer，最大数据流动吞吐，单位 MB/s；schema 允许值为 600、1200、1500，且数据流动吞吐必须小于文件系统 IO 带宽。CPFS 的 IO 带宽在创建文件系统时随 `Bandwidth`/`Capacity` 确定（`Bandwidth` 单位 Mbps，见 [NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)），两者单位不同，选档前先确认既有文件系统的带宽余量，换算与完整比较规则以官方定义为准。需求限定单一档位时在参数 `AllowedValues` 收敛，不代表产品枚举只有该值。

## 可选能力

仅在需求启用时写入：

- `AutoRefreshPolicy`：仅对 CPFS 生效。默认 `None`，需通过数据流动任务手动导入更新。使用 `ImportChanged` 自动导入时，同时填写非空的 `AutoRefreshs` 列表。
- `AutoRefreshs[].RefreshPath`：列表中的每项指定一个需自动刷新的目录。目录必须已存在于 CPFS，位于该 DataFlow 关联的 Fileset 内，按官方文档使用首尾带 `/` 的路径（UTF-8，长度 2~1024）。列表省略或没有有效刷新目录时，仅设置 `ImportChanged` 不会自动导入源端变更。
- `AutoRefreshInterval`：自动更新检查间隔，默认 10 分钟，范围 5~525600 分钟。
- `SourceSecurityType`：源端需要安全防护时使用，schema 允许 `SSL`。
- `Description`：2~128 个字符，须以字母或汉字开头，不得以 `http://` 或 `https://` 开头；schema 的 `AllowedPattern` 为 `^(?!http://|https://)[a-zA-Z一-龥][0-9a-zA-Z:-_]{1,127}$`，完整字符约束按该模式核对。

## 输出与局部示例

可引用输出：`Fn::GetAtt` 支持 `DataFlowId`、`FileSystemId`；需要数据流动标识时取 `DataFlowId`，后者回显所属文件系统。

以下为最小局部片段；逻辑 ID、参数名与输出名以需求为准，既有对象经参数传入。

```yaml
Resources:
  <数据流动逻辑ID>:
    Type: ALIYUN::NAS::DataFlow
    Properties:
      FileSystemId: {Ref: <文件系统ID参数>}
      FsetId: {Ref: <文件集ID参数>}
      SourceStorage: {Ref: <源存储路径参数>}
      Throughput: {Ref: <吞吐参数>}
```

```yaml
Outputs:
  <数据流动ID输出名>:
    Value:
      Fn::GetAtt: [<数据流动逻辑ID>, DataFlowId]
```

`Throughput` 参数用 Number 类型承载整数档位；同栈创建时把 `FileSystemId`、`FsetId` 改为对应资源的 `Fn::GetAtt`。需求要求按条件启用时，用 `Fn::Equals` 声明条件，资源与输出写同一个 `Condition`。

## 静态校验与易错边界

- 静态核对：四个必填属性均在 `Properties` 下并绑定已声明参数或资源；`Throughput` 取值在 schema 枚举内；`Fn::GetAtt` 属性限于 `DataFlowId`、`FileSystemId`。
- `Throughput` 是整数档位，不是任意带宽值；小于文件系统 IO 带宽、OSS 存储桶同地域且存在、文件集属于目标文件系统，都由调用方输入与既有环境保证，静态校验不验证云端地域、归属关系、带宽余量或配额。
- 模板校验通过或资源创建成功不等于数据已完成导入/导出；启用自动导入后，在配置的刷新目录对应的 OSS 路径新增或更新测试对象，等待刷新后从 CPFS 读取，确认实际内容已更新。
- 不要把 `DataFlow` 当成挂载点或权限组；非 CPFS 文件系统是否支持数据流动、各部署模式的条件必选项，依据官方资源定义核对，不凭记忆补造。
- 创建失败时按依赖链自上游向下游排查：目标文件系统存在且类型适用 → 文件集归属该文件系统 → 源存储与文件系统同地域、路径格式正确 → 吞吐档位在 schema 枚举内且小于文件系统 IO 带宽。资源存在但未自动导入时，另核对策略、刷新目录和检查间隔；修正对应输入后再提交，归属关系与带宽余量需在目标环境核对。
- 变更既有数据流动前，先到 [官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-dataflow) 确认哪些属性允许更新；本页未收录更新语义，不要按创建期约束推断可原地修改。

## 官方来源

- `ALIYUN::NAS::DataFlow`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-dataflow
- `ALIYUN::NAS::Fileset`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-fileset
- 文件存储 NAS 产品入口：https://help.aliyun.com/zh/nas/
