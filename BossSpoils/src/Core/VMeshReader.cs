using System;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;

namespace BossSpoils.Core
{
    /// <summary>
    /// Reads the small binary mesh format written by export_vmesh in art/blender/bslib.py.
    /// Valheim ships without a runtime FBX/glTF importer and building AssetBundles
    /// needs the Unity editor, so the Blender pipeline exports geometry that is
    /// already converted to Unity space (Y up, left handed, clockwise winding).
    ///
    /// Layout (little endian):
    ///   char[4]  "VMSH"
    ///   uint32   version (1)
    ///   uint32   flags   (1 = normals, 2 = uv0, 4 = colors, 8 = tangents)
    ///   uint32   vertexCount
    ///   uint32   submeshCount
    ///   float[3] boundsMin, float[3] boundsMax
    ///   float[3] positions[vertexCount]
    ///   float[3] normals[vertexCount]    if flags &amp; 1
    ///   float[2] uv0[vertexCount]        if flags &amp; 2
    ///   byte[4]  colors[vertexCount]     if flags &amp; 4
    ///   float[4] tangents[vertexCount]   if flags &amp; 8
    ///   per submesh: uint32 indexCount, uint32 indices[indexCount]
    /// </summary>
    internal static class VMeshReader
    {
        public const uint FlagNormals = 1;
        public const uint FlagUv0 = 2;
        public const uint FlagColors = 4;
        public const uint FlagTangents = 8;

        public static Mesh Read(byte[] data, string name)
        {
            using (var reader = new BinaryReader(new MemoryStream(data), Encoding.ASCII))
            {
                string magic = new string(reader.ReadChars(4));
                if (magic != "VMSH")
                {
                    throw new InvalidDataException($"Not a vmesh file (magic '{magic}')");
                }

                uint version = reader.ReadUInt32();
                if (version != 1)
                {
                    throw new InvalidDataException($"Unsupported vmesh version {version}");
                }

                uint flags = reader.ReadUInt32();
                int vertexCount = checked((int)reader.ReadUInt32());
                int submeshCount = checked((int)reader.ReadUInt32());
                Vector3 boundsMin = ReadVector3(reader);
                Vector3 boundsMax = ReadVector3(reader);

                if (vertexCount <= 0 || submeshCount <= 0 || submeshCount > 16)
                {
                    throw new InvalidDataException($"Bad vmesh header: {vertexCount} vertices, {submeshCount} submeshes");
                }

                var mesh = new Mesh { name = name };
                if (vertexCount > 65535)
                {
                    mesh.indexFormat = IndexFormat.UInt32;
                }

                var positions = new Vector3[vertexCount];
                for (int i = 0; i < vertexCount; i++)
                {
                    positions[i] = ReadVector3(reader);
                }
                mesh.vertices = positions;

                if ((flags & FlagNormals) != 0)
                {
                    var normals = new Vector3[vertexCount];
                    for (int i = 0; i < vertexCount; i++)
                    {
                        normals[i] = ReadVector3(reader);
                    }
                    mesh.normals = normals;
                }

                if ((flags & FlagUv0) != 0)
                {
                    var uvs = new Vector2[vertexCount];
                    for (int i = 0; i < vertexCount; i++)
                    {
                        uvs[i] = new Vector2(reader.ReadSingle(), reader.ReadSingle());
                    }
                    mesh.uv = uvs;
                }

                if ((flags & FlagColors) != 0)
                {
                    var colors = new Color32[vertexCount];
                    for (int i = 0; i < vertexCount; i++)
                    {
                        colors[i] = new Color32(reader.ReadByte(), reader.ReadByte(), reader.ReadByte(), reader.ReadByte());
                    }
                    mesh.colors32 = colors;
                }

                bool hasTangents = (flags & FlagTangents) != 0;
                if (hasTangents)
                {
                    var tangents = new Vector4[vertexCount];
                    for (int i = 0; i < vertexCount; i++)
                    {
                        tangents[i] = new Vector4(reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle());
                    }
                    mesh.tangents = tangents;
                }

                mesh.subMeshCount = submeshCount;
                for (int s = 0; s < submeshCount; s++)
                {
                    int indexCount = checked((int)reader.ReadUInt32());
                    if (indexCount % 3 != 0)
                    {
                        throw new InvalidDataException($"Submesh {s} index count {indexCount} is not a multiple of 3");
                    }

                    var indices = new int[indexCount];
                    for (int i = 0; i < indexCount; i++)
                    {
                        int index = checked((int)reader.ReadUInt32());
                        if (index >= vertexCount)
                        {
                            throw new InvalidDataException($"Submesh {s} index {index} out of range");
                        }
                        indices[i] = index;
                    }
                    mesh.SetTriangles(indices, s, false);
                }

                if ((flags & FlagNormals) == 0)
                {
                    mesh.RecalculateNormals();
                }
                if (!hasTangents && (flags & FlagUv0) != 0)
                {
                    mesh.RecalculateTangents();
                }

                var bounds = new Bounds();
                bounds.SetMinMax(boundsMin, boundsMax);
                mesh.bounds = bounds;
                mesh.UploadMeshData(false);
                return mesh;
            }
        }

        private static Vector3 ReadVector3(BinaryReader reader) =>
            new Vector3(reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle());
    }
}
