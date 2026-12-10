# NAS 文件集（Fileset）

本页是 [文件存储 NAS 主参考](knowledge://clouds/aliyun/products/nas/nas.md) 的专题，覆盖 `ALIYUN::NAS::Fileset` 的用途、依赖、字段约束与局部示例。适用于在已有文件系统下按目录粒度创建管理单元。

## 何时采用

- 已有文件系统，需要在其下创建目录级管理单元，而不是新建整套 NAS 链路。
- 典型场景是在已有 CPFS 文件系统下新建文件集；其他文件系统类型是否支持 Fileset 未在离线官方资料中确认，使用前查询目标官方 ROS Schema，不得把 CPFS 场景推广为产品全局限制。

依赖关系：`Fileset` 通过 `FileSystemId` 依附于已有文件系统；`FileSystemPath` 指定文件集绝对路径。它不声明网络或权限组属性，不产生挂载域名，也不替代 `MountTarget`；客户端网络接入与访问放行仍由挂载点与权限组/规则承担。文件集还可作为数据流动的绑定对象：`ALIYUN::NAS::DataFlow` 通过 `FsetId` 引用文件集，见 [NAS 数据流动](knowledge://clouds/aliyun/products/nas/nas-dataflow.md)。

## 字段与输出

以下属性均位于 `ALIYUN::NAS::Fileset` 的 `Properties` 下：

- `FileSystemId`：必填 String，目标文件系统 ID；CPFS 文件系统 ID 必须以 `cpfs-` 开头，官方示例形如 `cpfs-099394bd928c****`。同栈文件系统用 `Fn::GetAtt [<文件系统逻辑ID>, FileSystemId]`，已有文件系统经无默认值的 String 参数 `Ref` 传入。
- `FileSystemPath`：必填 String，文件集的绝对路径；所指定路径的父目录必须是已存在的目录，CPFS 另有路径限制，完整规则以官方文档/schema 为准。
- `Description`：可选 String，2~128 个字符，须以字母开头；其余字符约束以官方文档为准，仅在需求要求时写入。

可引用输出：`Fn::GetAtt` 支持 `FsetId`、`FileSystemId`、`FileSystemPath`。需要输出文件集标识时取 `FsetId`；后两者回显所属文件系统与路径。

## 局部示例

以下为最小局部片段；逻辑 ID、参数名与输出名以任务指定为准。

```yaml
Resources:
  <文件集逻辑ID>:
    Type: ALIYUN::NAS::Fileset
    Properties:
      FileSystemId: {Ref: <文件系统ID参数>}
      FileSystemPath: {Ref: <文件集路径参数>}
      Description: {Ref: <描述参数>}
```

```yaml
Outputs:
  <文件集ID输出名>:
    Value:
      Fn::GetAtt: [<文件集逻辑ID>, FsetId]
```

若文件系统与文件集同栈创建，把 `FileSystemId` 改为 `Fn::GetAtt [<文件系统逻辑ID>, FileSystemId]`；`Description` 仅在需求明确要求时写入。

## 静态校验与易错边界

- 静态核对：必填 `FileSystemId` 与 `FileSystemPath` 均已声明且经 `Ref` 或 `Fn::GetAtt` 绑定到已声明对象；`Fn::GetAtt` 属性限于 `FsetId`、`FileSystemId`、`FileSystemPath`。
- `FileSystemPath` 为绝对路径且父目录已存在、文件系统 ID 与目标一致，由调用方输入与既有环境保证；离线校验不验证云端目录状态。
- 不要把 Fileset 当成挂载点或权限组；创建 Fileset 不改变既有挂载关系，也不代表客户端已经可以访问。
- 其他部署模式的条件必选项依据官方资源定义核对，未覆盖字段不要凭记忆补造。

## 官方来源

- `ALIYUN::NAS::Fileset`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-fileset
- 文件存储 NAS 产品入口：https://help.aliyun.com/zh/nas/
